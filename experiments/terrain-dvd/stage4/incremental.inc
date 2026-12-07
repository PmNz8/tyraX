// A single journal owns the unfinished hypothetical topology and leases.
// It can be dropped without touching any published or renderer-owned state.
enum class Phase { Donor, Split, Recovery };
struct Journal {
  QueryKey key{}; Phase phase=Phase::Split;
  bool active=false,completed=false,targetReached=false;
  unsigned revision=0,lastSeen=0,leaves=0,cursor=0,contiguous=0;
  regular_dvd::Topology shape{};
  Capacity memory{};
  Certificate proof{};
};
inline Journal journal;
inline unsigned sliceFrame=~0u,sliceTicks=0,sliceAtoms=0;
inline bool deferred=false,deferredInFrame=false;
constexpr unsigned atomLimit=8,tickLimit=95500;
inline void startSlice(){
  if(sliceFrame==epoch)return;
  sliceFrame=epoch;sliceTicks=sliceAtoms=0;deferredInFrame=false;
  if(journal.active && (journal.revision!=resourceRevision || epoch-journal.lastSeen>1)){
    journal.active=false;++planner_counts::frame.abandoned;
  }
}
inline void beginJournal(QueryKey key){
  if(physicalRevision!=resourceRevision){
    baselineMemory=physical();baselineMemory.prepareGaps();physicalRevision=resourceRevision;
  }
  journal.key=key;journal.revision=resourceRevision;journal.lastSeen=epoch;
  journal.active=true;journal.completed=false;journal.proof.steps=journal.proof.reason=0;
  journal.proof.first=qdvd::Kind::None;journal.proof.overflow=false;
  journal.leaves=store.cut.stats.wholeCut.bags;journal.shape=layout;journal.memory=baselineMemory;
  journal.phase=key.kind==Query::Funding || key.kind==Query::Merge?Phase::Donor:Phase::Split;
  if(key.kind==Query::Waiting)for(auto& l:journal.memory.leases)l.fence=false;
}
inline void advanceRecovery(){
  auto& j=journal;const auto& shape=j.shape;
  while(j.cursor<maxSlots){
    const auto& l=j.memory.leases[j.cursor++];
    if(!l.active || !l.published || l.id==0 || (l.id-1)%4!=0)continue;
    const unsigned p=(l.id-1)/4;
    if(p<frontierFirst || !shape.legalMerge(p))continue;
    bool quartet=true;
    for(unsigned child=1;child<=4;++child){
      const auto t=regular_dvd::tile(4*p+child,shape.width);
      if(proofOwner(shape,t.x,t.z)!=4*p+child){quartet=false;break;}
    }
    if(!quartet)continue;
    Transaction tx{};
    bool safe=shape.propose(store.cut.offer(qdvd::Kind::Merge,p),tx);
    if(safe){
      unsigned blocks=0;
      for(unsigned k=0;k<tx.count;++k)blocks+=slotBlocks(tx.variants[k].mask);
      if(j.leaves+1+tx.count>maxSlots || j.contiguous<blocks){
        auto future=j.memory;int slots[12]{};
        safe=!future.acquire(tx,slotBlocks,slots).reason;
      }
    }
    if(!safe){j.proof.reason=terrain_scheduler::Fence;j.completed=true;}
    return;
  }
  j.completed=j.targetReached;j.phase=Phase::Split;
}
inline void advanceJournal(){
  auto& j=journal;
  if(j.phase==Phase::Recovery){advanceRecovery();return;}
  const auto k=j.key;const bool merge=j.phase==Phase::Donor;
  if(merge && k.kind==Query::Funding)for(unsigned n=k.target;;n=(n-1)/4){
    if(n==k.source){j.proof.reason=terrain_scheduler::Shape;j.completed=true;return;}
    if(!n)break;
  }
  const unsigned target=merge && k.kind==Query::Funding?k.source:k.target;
  Assessment a{};
  if(!structuralStep(j.shape,j.memory,store.cut.offer(merge?qdvd::Kind::Merge:qdvd::Kind::Split,target),j.proof,a)){
    j.completed=true;return;
  }
  if(k.kind==Query::Merge){j.completed=true;return;}
  j.shape.commit(a.tx);j.memory.afterCompletion(a.tx,a.slots);
  if(merge){
    j.leaves-=3;const unsigned first=dependency(j.shape,k.target);
    if(first!=dependency(layout,k.target) || first==k.source){j.proof.reason=terrain_scheduler::Shape;j.completed=true;}
    j.phase=Phase::Split;return;
  }
  j.leaves+=3;j.targetReached=a.tx.cut.parent==target;
  if(!j.targetReached)++planner_counts::frame.steps;
  if(j.leaves+1+9<=maxSlots && a.physical.largestFreeBytes>=9u*49152u){j.completed=j.targetReached;return;}
  j.cursor=0;j.contiguous=j.memory.largestGap();j.phase=Phase::Recovery;
}
inline const Certificate& certificate(QueryKey key){
  refreshResources();startSlice();deferred=false;
  auto& set=proofCache[(key.target*11u+key.source*7u+unsigned(key.kind))&(proofSets-1)];
  auto* victim=&set[0];
  for(auto& entry:set){
    if(entry.revision==resourceRevision && entry.key==key){
      ++planner_counts::frame.hits;entry.used=++clockUse;return entry.proof;
    }
    if(entry.revision!=resourceRevision || (victim->revision==resourceRevision && entry.used<victim->used))victim=&entry;
  }
  if(journal.active && journal.revision!=resourceRevision){journal.active=false;++planner_counts::frame.abandoned;}
  const bool owns=!journal.active || journal.key==key;
  if(owns && journal.active)journal.lastSeen=epoch;
  while(owns && sliceAtoms<atomLimit && sliceTicks<tickLimit){
    const unsigned start=planner_counts::timer();
    if(!journal.active){beginJournal(key);++planner_counts::frame.misses;}
    advanceJournal();++sliceAtoms;++planner_counts::frame.atoms;
    const planner_counts::Word elapsed=planner_counts::timer()-start;sliceTicks+=elapsed;
    planner_counts::frame.maxOperation=std::max(planner_counts::frame.maxOperation,elapsed);
    if(journal.completed){
      journal.active=false;
      if(victim->revision==resourceRevision)++planner_counts::frame.evictions;
      victim->key=key;victim->revision=resourceRevision;victim->used=++clockUse;
      victim->proof=journal.proof;return victim->proof;
    }
  }
  ++planner_counts::frame.deferred;deferred=deferredInFrame=true;
  static const Certificate pending=[](){Certificate c{};c.reason=terrain_scheduler::Shape;return c;}();
  return pending;
}
inline bool queryDeferred(){return deferred;}

