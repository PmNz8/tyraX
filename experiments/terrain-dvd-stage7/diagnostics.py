"""Per-frame certificate and physical observations. Bounded detail plus exact attempt count."""
from compose7 import edit, once


def journal(d):
    p=d/"proof.inc"
    s=p.read_text()
    s=once(s,"inline Journal journal;", """inline Journal journal;
inline unsigned evaluation=0;
inline probe6::Detail* audit7(){
  return s6::current?probe6::log.details+observation:nullptr;
}
inline void outcome(QueryKey k,unsigned reason){
  if(auto* d=audit7()){
    unsigned ix=d->attempts++;
    if(ix<8)d->eval[ix]=(k.target+1)|(k.source<<11)|(unsigned(k.kind)<<22)|(reason<<24);
  }
}""")
    s=once(s,"  journal.key=key;", """  ++evaluation;if(auto* d=audit7())d->startEval=evaluation;
  journal.key=key;""")
    s=s.replace("journal.active=false;++planner_counts::frame.abandoned;", "if(auto* d=audit7())d->abandonEval=evaluation;journal.active=false;++planner_counts::frame.abandoned;")
    s=once(s,"  if(owns && journal.active)journal.lastSeen=epoch;", """  if(owns && journal.active && sliceAtoms<atomLimit && sliceTicks<tickLimit &&
      (sliceAtoms==0 || planner_counts::timer()-planStarted<211000))if(auto* d=audit7())d->resumeEval=evaluation;
  if(owns && journal.active)journal.lastSeen=epoch;""")
    s=once(s,"      victim->key=key;", "      if(auto* d=audit7())d->endEval=evaluation;\n      victim->key=key;")
    s=once(s,"if(key.kind==Query::Split && exceedsSplitSlots(key.target)){","if(key.kind==Query::Split && exceedsSplitSlots(key.target)){\n    outcome(key,4);")
    s=once(s,"  if(!proof.overflow)return affordable(proof,view);", """  if(!proof.overflow)outcome(key,deferred?128:proof.reason?proof.reason:affordable(proof,view)?0:2);
  if(!proof.overflow)return affordable(proof,view);""")
    s=once(s,"  step.physical=memory.acquire(step.tx,slotBlocks,step.slots);", """  step.physical=memory.acquire(step.tx,slotBlocks,step.slots);
  if(s6::current){
    auto* p=probe6::log.details+observation;auto& m=step.physical;
    if(m.uniquePeak>=p->observedPeak){p->observedPeak=m.uniquePeak;p->incoming=m.incomingBytes;
      p->protectedB=m.protectedBytes;p->freeBlock=m.largestFreeBytes;}
  }""")
    p.write_text(s,newline="\n")
    edit(d,"qcut.hpp",("    for(unsigned i=0;i<o.splitCount;++i){","""    if(o.splitCount && s6::current)
      probe6::log.details[s6::current-s6::rows].age=planningFrame_-demandFrame_[o.splits[0].id];
    for(unsigned i=0;i<o.splitCount;++i){"""))
