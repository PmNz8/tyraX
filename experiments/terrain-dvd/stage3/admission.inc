using Capacity=terrain_scheduler::Capacity<maxSlots>;
using Footprint=terrain_scheduler::Footprint;
using Transaction=regular_dvd::Transaction;
inline unsigned beneficiary=~0u, donor=~0u;
inline unsigned slotBlocks(unsigned mask){
  return (qregular::pattern(16,mask,stripMode).records+blockRecords-1)/blockRecords;
}
inline Capacity physical(){
  Capacity state{};
  state.arenaBlocks=totalRecords/blockRecords;state.blockBytes=blockRecords*32;
  for(unsigned i=0;i<maxSlots;++i){
    const auto& s=store.slots[i];if(s.state==State::Empty)continue;
    state.leases[i]={s.id,s.mask,s.start/blockRecords,s.blocks,epoch-(s.drew?s.lastDraw:s.birth),
      true,store.find(s.id)==int(i),s.id==0,s.held,s.drew && epoch-s.lastDraw<2};
  }
  return state;
}
struct Assessment {
  Transaction tx{};
  qdvd::Cost next{};
  Footprint physical{};
  int slots[12]{};
  unsigned reason=0;
};
inline unsigned dependency(const regular_dvd::Topology& shape,unsigned target){
  unsigned n=target;
  for(;;){unsigned p=shape.prerequisite(n);if(p==n)return n;n=p;}
}
inline qdvd::Cost afterCost(const regular_dvd::Topology& shape,const Transaction& tx,
                           const qdvd::View& view,qdvd::Cost cost){
  const auto& c=tx.cut;
  for(unsigned j=0;j<c.oldCount;++j)cost=cost-visibleCost(c.oldNodes[j],shape.masks[c.oldNodes[j]],view);
  for(unsigned j=0;j<tx.count;++j){
    const auto v=tx.variants[j];
    if(j>=c.newCount)cost=cost-visibleCost(v.id,shape.masks[v.id],view);
    cost=cost+visibleCost(v.id,v.mask,view);
  }
  return cost;
}
inline bool nonIncreasing(qdvd::Cost a,qdvd::Cost b){
  return a.triangles<=b.triangles && a.records<=b.records && a.bags<=b.bags && a.packages<=b.packages;
}
inline Assessment assess(const regular_dvd::Topology& shape,Capacity& memory,qdvd::Change change,
                         const qdvd::View& view,qdvd::Cost before) {
  Assessment a{};
  if(change.kind==qdvd::Kind::Split)change=store.cut.offer(change.kind,dependency(shape,change.parent));
  if(!shape.propose(change,a.tx)){a.reason=terrain_scheduler::Shape;return a;}
  a.next=afterCost(shape,a.tx,view,before);
  if(!limits.fits(a.next) && !(change.kind==qdvd::Kind::Merge && nonIncreasing(a.next,before)))
    a.reason|=terrain_scheduler::Visible;
  for(unsigned j=0;j<a.tx.count;++j){
    unsigned id=a.tx.variants[j].id;
    if(failed[id] || (residentCount>0 && int(id)>=residentCount))a.reason|=terrain_scheduler::Data;
  }
  a.physical=memory.acquire(a.tx,slotBlocks,a.slots);
  a.reason|=a.physical.reason;
  return a;
}
inline bool canRecover(const regular_dvd::Topology& initial,unsigned oldLeaves,const Assessment& a,Capacity& memory) {
  // At most eight edge neighbours and one parent can enter a legal merge.
  // This is a cheap sufficient test. At the boundary inspect the actual
  // post-split parents, their stitch masks, reusable leases and footprints.
  const unsigned leaves=oldLeaves+3;
  if(leaves+1+9<=maxSlots && a.physical.largestFreeBytes>=9u*49152u)return true;
  auto shape=initial;shape.commit(a.tx);memory.afterCompletion(a.tx,a.slots);
  for(const auto& l:memory.leases){
    if(!l.active || !l.published || l.id==0 || (l.id-1)%4!=0)continue;
    const unsigned p=(l.id-1)/4;if(p<frontierFirst || !shape.legalMerge(p))continue;
    bool quartet=true;
    for(unsigned j=1;j<=4;++j){
      const auto t=regular_dvd::tile(4*p+j,shape.width);
      if(shape.owners[t.z*shape.width+t.x]!=4*p+j){quartet=false;break;}
    }
    if(!quartet)continue;
    Transaction tx{};if(!shape.propose(store.cut.offer(qdvd::Kind::Merge,p),tx))return false;
    auto future=memory;int ids[12]{};
    if(future.acquire(tx,slotBlocks,ids).reason)return false;
  }
  return true;
}
inline Assessment fullSplit(const regular_dvd::Topology& start,Capacity& memory,unsigned target,
                            const qdvd::View& view,qdvd::Cost before,unsigned leaves) {
  const auto change=store.cut.offer(qdvd::Kind::Split,target);
  auto a=assess(start,memory,change,view,before);
  if(a.reason)return a;
  auto checked=memory;
  if(!canRecover(start,leaves,a,checked)){a.reason|=terrain_scheduler::Fence;return a;}
  if(a.tx.cut.parent==target)return a;
  auto shape=start;
  auto step=a;
  // Each step replaces one leaf by four. Failed closures leave the live cut unchanged.
  while(step.tx.cut.parent!=target){
    shape.commit(step.tx);memory.afterCompletion(step.tx,step.slots);leaves+=3;
    step=assess(shape,memory,change,view,step.next);
    if(step.reason){a.reason=step.reason;return a;}
    checked=memory;
    if(!canRecover(shape,leaves,step,checked)){a.reason=terrain_scheduler::Fence;return a;}
  }
  return a;
}
inline Assessment now(qdvd::Change c,const qdvd::View& v){
  auto memory=physical();
  if(c.kind==qdvd::Kind::Split)return fullSplit(layout,memory,c.parent,v,store.cut.stats.visible,store.cut.stats.wholeCut.bags);
  return assess(layout,memory,c,v,store.cut.stats.visible);
}
inline bool waitingForFence(unsigned target,const qdvd::View& v){
  auto m=physical();
  for(auto& l:m.leases)l.fence=false;
  return !fullSplit(layout,m,target,v,store.cut.stats.visible,store.cut.stats.wholeCut.bags).reason;
}
inline bool mergeFits(unsigned id,const qdvd::View& view){
  return !now(store.cut.offer(qdvd::Kind::Merge,id),view).reason;
}
inline void refusal(unsigned id,const qdvd::View& v,const Assessment& a) {
#ifndef STAGE3_HOST
  // Bounded optical observation; timing builds take the first return.
  if(!trace || observation%60 || !a.reason)return;
  static unsigned frame=~0u;static float best=0;
  if(frame!=observation){frame=observation;best=0;}
  const float distance=std::sqrt(qdvd::distanceSquared(v.eye,store.nodes[id].traversal));
  const float rank=store.nodes[id].error*v.focalPx/std::max(.1f,distance);
  if(rank<=best)return;
  best=rank;const auto& f=a.physical;
  event(55,id,a.tx.cut.parent,a.reason,unsigned(rank*1000));
  event(56,id,f.occupied,f.reclaimable,f.uniquePeak);
  event(57,id,f.incomingBytes,f.protectedBytes,f.largestFreeBytes);
  event(58,id,f.published,(f.pinned<<16)|f.incoming,f.protectedSlots);
  event(59,id,a.next.triangles,store.cut.stats.visible.triangles,unsigned(distance*1000));
  for(unsigned j=0;j<a.tx.count;++j)event(60,id,j,a.tx.variants[j].id,a.tx.variants[j].mask);
#endif
}
inline bool splitFits(unsigned id,const qdvd::View& view){
  const auto a=now(store.cut.offer(qdvd::Kind::Split,id),view);
  refusal(id,view,a);return a.reason==0;
}
inline bool finances(unsigned source,unsigned target,const qdvd::View& view){
  for(unsigned n=target;;n=(n-1)/4){if(n==source)return false;if(!n)break;}
  auto mem=physical();
  auto m=assess(layout,mem,store.cut.offer(qdvd::Kind::Merge,source),view,store.cut.stats.visible);
  if(m.reason)return false;
  auto shape=layout;shape.commit(m.tx);mem.afterCompletion(m.tx,m.slots);
  // A donor must not undo the balance prerequisite of the named target.
  if(dependency(shape,target)!=dependency(layout,target) || dependency(shape,target)==source)return false;
  return !fullSplit(shape,mem,target,view,m.next,store.cut.stats.wholeCut.bags-3).reason;
}
inline void funding(unsigned source,unsigned target){beneficiary=target;donor=source;}
