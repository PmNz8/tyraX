// Structural certificates contain only immutable node IDs and old/new stitch masks.
// Visibility and all four work limits are applied again for the current camera.
enum class Query : unsigned char { Split, Merge, Waiting, Funding };
struct QueryKey {
  Query kind;
  unsigned target, source;
  bool operator==(const QueryKey& b) const {
    return kind==b.kind && target==b.target && source==b.source;
  }
};
struct Price {
  struct Variant { unsigned id; unsigned char before, after; };
  Variant variants[16]{};
  unsigned count=0;
  bool merge=false;
  void capture(const regular_dvd::Topology& shape,const Transaction& tx) {
    count=0;merge=tx.cut.kind==qdvd::Kind::Merge;
    for(unsigned j=0;j<tx.cut.oldCount;++j){
      const unsigned id=tx.cut.oldNodes[j];
      variants[count++]={id,static_cast<unsigned char>(shape.masks[id]),16};
    }
    for(unsigned j=0;j<tx.count;++j){
      const auto v=tx.variants[j];
      variants[count++]={v.id,static_cast<unsigned char>(j<tx.cut.newCount?16:shape.masks[v.id]),
                         static_cast<unsigned char>(v.mask)};
    }
  }
};
struct Certificate {
  static constexpr unsigned maxSteps=6;
  Price price[maxSteps]{};
  unsigned steps=0, reason=0, parent=0;
  qdvd::Kind first=qdvd::Kind::None;
  bool overflow=false;
};
struct ProofEntry { QueryKey key{}; unsigned revision=0,used=0; Certificate proof{}; };
constexpr unsigned proofSets=16, proofWays=4;
inline ProofEntry proofCache[proofSets][proofWays]{};
inline unsigned resourceRevision=1, resourceFrame=~0u, lastCut=0, lastSequence=0;
inline unsigned faultRevision=0,lastFault=0,lastFrontier=~0u,lastResident=~0u,lastStrip=~0u;
inline unsigned clockUse=0,physicalRevision=0;
inline Capacity baselineMemory{};
struct LeaseKey { unsigned stamp, roles; };
inline LeaseKey previousLeases[maxSlots]{};
inline void refreshResources() {
  if(resourceFrame==epoch)return;
  const bool wrap=resourceFrame!=~0u && epoch<resourceFrame;
  resourceFrame=epoch;
  bool changed=wrap || lastCut!=store.cut.revision() || lastSequence!=store.sequence ||
    lastFault!=faultRevision || lastFrontier!=frontierFirst || lastResident!=unsigned(residentCount) ||
    lastStrip!=unsigned(stripMode);
  for(unsigned i=0;i<maxSlots;++i){
    const auto& s=store.slots[i];
    LeaseKey next{};
    if(s.state!=State::Empty){
      const unsigned stamp=s.drew?s.lastDraw:s.birth, age=epoch-stamp;
      // Exactly preserve victim ordering and ties. Continuously redrawn leases move
      // together. Absolute timestamps distinguish every older victim.
      next.roles=1u|(unsigned(s.held)<<1)|(unsigned(s.drew && age<2)<<2)|
                 (unsigned(age==0)<<3)|(unsigned(age==1)<<4);
      next.stamp=age<2?0:stamp;
    }
    const auto old=previousLeases[i];changed|=next.roles!=old.roles || next.stamp!=old.stamp;
    previousLeases[i]=next;
  }
  lastCut=store.cut.revision();lastSequence=store.sequence;lastFault=faultRevision;
  lastFrontier=frontierFirst;lastResident=unsigned(residentCount);lastStrip=stripMode;
  if(changed){
    ++planner_counts::frame.invalidations;
    if(++resourceRevision==0){for(auto& set:proofCache)for(auto& e:set)e.revision=0;resourceRevision=1;physicalRevision=0;}
  }
}
inline void dirtyResources(){resourceFrame=~0u;}
inline bool structuralStep(const regular_dvd::Topology& shape,Capacity& memory,qdvd::Change c,
                           Certificate& out,Assessment& step){
  if(c.kind==qdvd::Kind::Split)c=store.cut.offer(c.kind,dependency(shape,c.parent));
  if(!shape.propose(c,step.tx)){out.reason=terrain_scheduler::Shape;return false;}
  if(out.steps==Certificate::maxSteps){out.overflow=true;return false;}
  if(out.steps==0){out.first=c.kind;out.parent=c.parent;}
  out.price[out.steps++].capture(shape,step.tx);
  for(unsigned j=0;j<step.tx.count;++j){
    const unsigned id=step.tx.variants[j].id;
    if(failed[id] || (residentCount>0 && int(id)>=residentCount)){out.reason=terrain_scheduler::Data;return false;}
  }
  step.physical=memory.acquire(step.tx,slotBlocks,step.slots);
  out.reason=step.physical.reason;
  return !out.reason;
}
inline void buildCertificate(QueryKey key,Certificate& out){
  if(physicalRevision!=resourceRevision){
    baselineMemory=physical();
    baselineMemory.prepareGaps();
    physicalRevision=resourceRevision;
  }
  auto memory=baselineMemory;
  if(key.kind==Query::Waiting)for(auto& l:memory.leases)l.fence=false;
  auto shape=layout;
  unsigned leaves=store.cut.stats.wholeCut.bags;
  if(key.kind==Query::Funding || key.kind==Query::Merge){
    unsigned source=key.kind==Query::Merge?key.target:key.source;
    if(key.kind==Query::Funding)for(unsigned n=key.target;;n=(n-1)/4){
      if(n==source){out.reason=terrain_scheduler::Shape;return;}
      if(!n)break;
    }
    Assessment step{};
    if(!structuralStep(shape,memory,store.cut.offer(qdvd::Kind::Merge,source),out,step) ||
       key.kind==Query::Merge)return;
    shape.commit(step.tx);memory.afterCompletion(step.tx,step.slots);leaves-=3;
    const unsigned first=dependency(shape,key.target);
    if(first!=dependency(layout,key.target) || first==source){out.reason=terrain_scheduler::Shape;return;}
  }
  for(;;){
    Assessment step{};
    if(!structuralStep(shape,memory,store.cut.offer(qdvd::Kind::Split,key.target),out,step))return;
    auto recovered=memory;
    if(!canRecover(shape,leaves,step,recovered)){out.reason=terrain_scheduler::Fence;return;}
    if(step.tx.cut.parent==key.target)return;
    ++planner_counts::frame.steps;
    shape.commit(step.tx);memory.afterCompletion(step.tx,step.slots);leaves+=3;
  }
}
inline const Certificate& certificate(QueryKey key){
  refreshResources();
  auto& set=proofCache[(key.target*11u+key.source*7u+unsigned(key.kind))&(proofSets-1)];
  auto* victim=&set[0];
  for(auto& e:set){
    if(e.revision==resourceRevision && e.key==key){
      ++planner_counts::frame.hits;e.used=++clockUse;return e.proof;
    }
    if(e.revision!=resourceRevision || (victim->revision==resourceRevision && e.used<victim->used))victim=&e;
  }
  ++planner_counts::frame.misses;
  if(victim->revision==resourceRevision)++planner_counts::frame.evictions;
  victim->key=key;victim->revision=resourceRevision;victim->used=++clockUse;
  auto& out=victim->proof;out.steps=out.reason=0;out.first=qdvd::Kind::None;out.overflow=false;
  const auto start=planner_counts::timer();
  buildCertificate(key,out);
  planner_counts::operation(start);
  return out;
}
struct ViewEntry { unsigned id, revision; bool visible; };
inline ViewEntry visibleCache[128]{};
inline unsigned viewRevision=0;
inline void newView(){
  if(++viewRevision==0){for(auto& e:visibleCache)e.revision=0;viewRevision=1;}
}
inline bool drawnIn(unsigned id,const qdvd::View& v){
  auto& e=visibleCache[(id*2654435761u)>>25];
  if(e.revision!=viewRevision || e.id!=id){
    e={id,viewRevision,qdvd::classify(v,store.nodes[id].draw,v.planeMask)>=0};
  }
  return e.visible;
}
inline qdvd::Cost patternCost(unsigned mask){
  if(mask>=16)return {};
  const auto p=qregular::pattern(16,mask,stripMode);
  return {p.triangles,p.records,1,p.packages};
}
inline bool affordable(const Certificate& proof,const qdvd::View& v){
  if(proof.reason)return false;
  auto cost=store.cut.stats.visible;
  for(unsigned k=0;k<proof.steps;++k){
    const auto& price=proof.price[k];auto next=cost;
    for(unsigned j=0;j<price.count;++j){
      const auto& item=price.variants[j];if(!drawnIn(item.id,v))continue;
      next=next-patternCost(item.before)+patternCost(item.after);
    }
    if(!limits.fits(next) && !(price.merge && nonIncreasing(next,cost)))return false;
    cost=next;
  }
  return true;
}
inline bool checkQuery(QueryKey key,const qdvd::View& view){
  ++planner_counts::frame.queries;
  const auto& proof=certificate(key);
  if(!proof.overflow)return affordable(proof,view);
  // Oversized dependency chains use the original unbounded-length exact path.
  ++planner_counts::frame.fallback;
  if(key.kind==Query::Funding)return referenceFinances(key.source,key.target,view);
  if(key.kind==Query::Waiting)return referenceWaiting(key.target,view);
  return !now(store.cut.offer(key.kind==Query::Merge?qdvd::Kind::Merge:qdvd::Kind::Split,key.target),view).reason;
}
inline bool splitFits(unsigned n,const qdvd::View& v){return checkQuery({Query::Split,n,0},v);}
inline bool mergeFits(unsigned n,const qdvd::View& v){return checkQuery({Query::Merge,n,0},v);}
inline bool waitingForFence(unsigned n,const qdvd::View& v){return checkQuery({Query::Waiting,n,0},v);}
inline bool finances(unsigned source,unsigned target,const qdvd::View& v){return checkQuery({Query::Funding,target,source},v);}
inline bool approve(qdvd::Change c,const qdvd::View& view,Transaction& tx){
  QueryKey key{c.kind==qdvd::Kind::Split?Query::Split:Query::Merge,c.parent,0};
  const auto& proof=certificate(key);
  if(proof.overflow){auto a=now(c,view);if(a.reason)return false;tx=a.tx;return true;}
  if(!affordable(proof,view))return false;
  // Obtain the exact, current epoch and masks for the atomic hand-off.
  return layout.propose(store.cut.offer(proof.first,proof.parent),tx);
}
