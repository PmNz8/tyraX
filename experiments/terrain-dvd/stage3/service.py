"""Apply the S2 policy to the already balanced S1 materialization."""
from trace_overlay import once,put

def apply(out,variant):
    p=out/'qcut.hpp';s=p.read_text()
    s=once(s,'return v.prefetchDistance>0 &&','return v.prefetchDistance>0 && (distanceSquared(v.eye,nodes_[n].traversal)<=4*v.prefetchDistance*v.prefetchDistance ||')
    s=once(s,'<=v.prefetchDistance*v.prefetchDistance;','<=v.prefetchDistance*v.prefetchDistance);')
    s=s.replace('seen ? v.eye : v.ahead','(seen || distanceSquared(v.eye,nodes_[n].traversal)<=4*v.prefetchDistance*v.prefetchDistance) ? v.eye : v.ahead')
    s=once(s,'if (prefetch) rank=0.01f*rank/(1.0f+rank);','''if (prefetch) {
        const float reach=2*v.prefetchDistance;
        rank=distanceSquared(v.eye,nodes_[n].traversal)<=reach*reach ?
             0.8f*rank : 0.01f*rank/(1.0f+rank);
      }''')
    old='    if (candidates.split.kind!=Kind::None) { lastOffer_='
    s=once(s,old,'''    // A genuinely higher-valued blocked need can buy capacity before an
    // unrelated lower-ranked split consumes it. The donor proves the closure.
    if(candidates.blockedPriority>0 && candidates.blockedPriority>1.34f*candidates.split.priority){
      Change trade{};
      fundedMerge(0,view,limits,static_cast<int>(view.planeMask),candidates,trade);
      if(trade.kind!=Kind::None){qdvd_game::funding(trade.parent,candidates.blockedNode);return trade;}
    }
'''+old)
    put(p,s)
    p=out/'transaction.inc';s=p.read_text()
    # Resolve funding and physical admission before the geometry slice starts.
    # A held transaction already owns all resources. At publication only the
    # view-dependent surface cost, topology revision and leases need rechecking.
    anchor='inline bool prepare(qdvd::Change c,const qdvd::View& view,bool boot=false) {'
    s=once(s,anchor,"""inline qdvd::Change selected{};
inline Transaction approved{};
inline unsigned checkedEpoch=~0u;
inline qdvd::Change selectWork(qdvd::Change c,const qdvd::View& view){
  if(job.active && beneficiary!=~0u && job.tx.cut.kind==qdvd::Kind::Merge &&
     job.tx.cut.parent==donor && store.cut.wantsSplit(beneficiary) && finances(donor,beneficiary,view))
    c=store.cut.offer(qdvd::Kind::Merge,donor);
  selected={};checkedEpoch=epoch;
  if(c.kind!=qdvd::Kind::None && (!job.active || c.parent!=job.tx.cut.parent || c.kind!=job.tx.cut.kind)){
    auto a=now(c,view);
    if(!a.reason){selected=a.tx.cut;approved=a.tx;}
  }
  return c;
}
inline bool stillFits(const Transaction& tx,const qdvd::View& view){
  auto before=store.cut.stats.visible;auto next=afterCost(layout,tx,view,before);
  return limits.fits(next) || (tx.cut.kind==qdvd::Kind::Merge && nonIncreasing(next,before));
}
"""+anchor)
    old='if(!layout.propose(c,job.tx) || (!boot && now(c,view).reason)){'
    s=once(s,old,"""bool accepted=false;
    if(boot)accepted=layout.propose(c,job.tx);
    else if(checkedEpoch==epoch && selected.kind==c.kind && selected.parent==c.parent &&
            selected.revision==c.revision){job.tx=approved;accepted=true;}
    else if(checkedEpoch!=epoch){
      // Checkpoint/test callers can invoke preparation without the render wrapper.
      const auto a=now(c,view);if(!a.reason){job.tx=a.tx;accepted=true;}
    }
    if(!accepted){""")
    s=once(s,'if(!boot && now(c,view).reason){','if(!boot && !stillFits(job.tx,view)){')
    s=once(s,'    job.active=true;', '''    if(!boot && c.kind==qdvd::Kind::Split && beneficiary==~0u){beneficiary=c.parent;donor=~0u;}
    job.active=true;''')
    put(p,s)
    p=out/'qdvd_runtime.hpp'
    put(p,once(p.read_text(),'const auto& change=previousChange;','const auto change=selectWork(previousChange,view);'))
    p=out/'admission.inc';s=p.read_text()
    s=once(s,'if(step.reason){a.reason=step.reason;return a;}','if(step.reason)return step;')
    s=once(s,'inline void funding(unsigned source,unsigned target){beneficiary=target;donor=source;}','''inline void funding(unsigned source,unsigned target){
  if(beneficiary!=target || donor!=source){
    if(beneficiary!=~0u && beneficiary!=target)event(53,beneficiary,donor,epoch,2);
    event(52,target,source,epoch,0);
  }
  beneficiary=target;donor=source;
}''')
    put(p,s)

    if variant=='S3':
        p=out/'regular_store.hpp';put(p,once(p.read_text(),'maxSlots=64','maxSlots=96'))

def ready_fixture(out):
    p=out/'bootstrap.inc';s=p.read_text()
    anchor='  store.disc.delay=faultDelay;'
    put(p,once(s,anchor,'''  // Explicit sidecar used only by the short R experiment. Read and expand
  // every variant needed by any first split of the initial four quadrants.
  if(FILE* cfg=std::fopen("cdrom0:\\\\QREADY.CFG;1","r")){
    std::fclose(cfg);
    if(frontierFirst!=1 || fixedCut){fail(80);return;}
    for(Word parent=1;parent<=4;++parent){
      regular_dvd::Transaction tx{};
      if(!layout.propose(store.cut.offer(qdvd::Kind::Split,parent),tx)){fail(81);return;}
      for(unsigned j=0;j<tx.count;++j){
        auto v=tx.variants[j];int i=store.reserve(v.id,v.mask);if(i<0){fail(82);return;}
        auto& slot=store.slots[i];
        while(slot.state!=State::Ready){store.advance(i,v.id,slot.generation,shade,true);if(slot.state==State::Failed){fail(83);return;}}
        slot.held=false;
      }
    }
  }
'''+anchor))
