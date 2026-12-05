// Called from startup with boot=true and from frame preparation otherwise.
struct Work {
  regular_dvd::Transaction tx{};
  int slot[12]{};
  Word generations[12]{};
  bool active=false;
} inline job;
inline Word cooldown[maxNodes]{};
inline Word prepBegin=0;
constexpr Word sliceDeadline=126812;
inline int stabilize=0,frontierDepth=1,fixedCut=0;
inline Word frontierFirst=1;
inline void clearWork(bool cancelled=false) {
  if(!job.active)return;
  for(Word k=0;k<job.tx.count;++k){
    const int i=job.slot[k]; if(i<0)continue;
    Slot& s=store.slots[i];
    if(cancelled)event(6,s.id,s.generation,s.birth,(job.tx.cut.parent<<4)|s.mask);
    s.held=false;
  }
  if(cancelled)++current.cancels;
  job.active=false;
}
inline qdvd::Cost visibleCost(Word id,Word mask,const qdvd::View& view){
  if(qdvd::classify(view,store.nodes[id].draw,view.planeMask)<0)return {};
  auto p=qregular::pattern(16,mask,stripMode);
  return {p.triangles,p.records,1,p.packages};
}
inline bool admit(const regular_dvd::Transaction& tx,const qdvd::View& view){
  auto cost=store.cut.stats.visible; auto before=cost;
  const auto& c=tx.cut;
  for(Word j=0;j<c.oldCount;++j)cost=cost-visibleCost(c.oldNodes[j],layout.masks[c.oldNodes[j]],view);
  for(Word j=0;j<tx.count;++j){
    const auto v=tx.variants[j];
    if(j>=c.newCount)cost=cost-visibleCost(v.id,layout.masks[v.id],view);
    cost=cost+visibleCost(v.id,v.mask,view);
  }
  if(limits.fits(cost))return true;
  return c.kind==qdvd::Kind::Merge && cost.triangles<=before.triangles &&
      cost.records<=before.records && cost.bags<=before.bags && cost.packages<=before.packages;
}
inline bool prepare(qdvd::Change c,const qdvd::View& view,bool boot=false) {
  if(!boot && stabilize && job.active){
    const auto prev=job.tx.cut;
    if(prev.revision==store.cut.revision() && prev.kind==qdvd::Kind::Split &&
       store.cut.wantsSplit(prev.parent) && !store.cut.stats.overBudget)
      c=store.cut.offer(prev.kind,prev.parent);
  }
  if(c.kind==qdvd::Kind::Split) {
    // One bounded transaction at a time. Fund a coarser neighbour first when required.
    unsigned n=c.parent,next=layout.prerequisite(n);
    while(next!=n){n=next;next=layout.prerequisite(n);}
    if(n!=c.parent)c=store.cut.offer(qdvd::Kind::Split,n);
  }
  if(job.active && (c.kind!=job.tx.cut.kind || c.parent!=job.tx.cut.parent ||
                    c.revision!=job.tx.cut.revision))clearWork(true);
  if(c.kind==qdvd::Kind::None)return false;
  if(!job.active){
    if(!layout.propose(c,job.tx) || (!boot && !admit(job.tx,view))){
      cooldown[c.parent]=epoch+12;++current.denied;return false;
    }
    job.active=true;std::fill_n(job.slot,12,-1);
    for(Word j=0;j<job.tx.count;++j){
      const auto v=job.tx.variants[j];
      if(failed[v.id] || (!boot && residentCount>0 && int(v.id)>=residentCount)){
        clearWork();cooldown[c.parent]=epoch+30;return false;
      }
      const int i=store.reserve(v.id,v.mask);
      if(i<0){++current.blockedRam;clearWork();pressure=8;cooldown[c.parent]=epoch+8;return false;}
      auto& s=store.slots[i];job.slot[j]=i;job.generations[j]=s.generation;
      event(1,v.id,s.generation,epoch,(c.parent<<4)|v.mask);
    }
  }
  // Acquire the latest selector epoch but retain every acquired lease.
  job.tx.cut=c;
  for(Word j=0;j<job.tx.count;++j){
    const auto v=job.tx.variants[j];auto& s=store.slots[job.slot[j]];
    if(s.id!=v.id || s.mask!=v.mask || s.generation!=job.generations[j]){fail(22);return false;}
    current.node=v.id; current.generation=s.generation;current.requestFrame=s.birth;
    while(s.state!=State::Ready && (boot || ticks()-prepBegin<sliceDeadline)){
      const auto r=store.advance(job.slot[j],v.id,s.generation,shade,boot);
      if(s.state==State::Failed){failed[v.id]=1;clearWork(true);return false;}
      if(r!=Pages::Hit)return false;
    }
    if(s.state!=State::Ready)return false;
  }
  if(!boot && !admit(job.tx,view)){clearWork(true);++current.denied;return false;}
  if(!store.cut.publish(c,[&](Word id){
    for(Word j=0;j<c.newCount;++j)if(job.tx.variants[j].id==id)return store.slots[job.slot[j]].state==State::Ready;
    return false;
  })){clearWork(true);return false;}
  for(Word j=0;j<c.oldCount;++j)store.deactivate(c.oldNodes[j]);
  layout.commit(job.tx);
  for(Word j=0;j<job.tx.count;++j){
    const int i=job.slot[j];auto& s=store.slots[i];
    store.activate(i);s.first=0;event(4,s.id,s.generation,s.birth,(c.parent<<4)|s.mask);
  }
  ++qdvd_mailbox.publications;
  if(c.kind==qdvd::Kind::Split)++current.splits;else ++current.merges;
  current.cutHash=(c.parent+1)|(c.kind==qdvd::Kind::Merge?0x80000000u:0);
  clearWork();return true;
}

