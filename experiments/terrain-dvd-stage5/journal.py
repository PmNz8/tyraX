"""Add bounded, windowed EE diagnostics to an already composed measured guest."""

from compose4 import once


def patch(overlay):
    p = overlay / "qdvd_stats.hpp"
    s = p.read_text()
    s = once(s, "inline Word bumped(", """// Preserve the base rich event stream even when the diagnostic buffer fills.
constexpr unsigned journalCapacity=12288;
inline Event journalEvents[journalCapacity]{};
inline unsigned journalCount=0,journalDropped=0;
inline bool journalWindow(){
  return trace && (pacedSpeed ? observation>=1908 && observation<2100
                              : observation>=1128 && observation<1208);
}
inline void journalEvent(unsigned kind,unsigned a,unsigned b,unsigned c,unsigned d){
  if(!journalWindow())return;
  if(journalCount==journalCapacity){++journalDropped;return;}
  journalEvents[journalCount++]={observation,kind,a,b,c,d};
}
inline void rankEvent(unsigned node,unsigned birth,unsigned position,float score,bool visible){
  unsigned bits;std::memcpy(&bits,&score,sizeof(bits));
  journalEvent(78,node,birth,position|(unsigned(visible)<<31),bits);
}
inline Word bumped(""")
    s = once(s, "  qdvd_mailbox.address=reinterpret_cast<Word>(output);", """
  if(trace){
    const unsigned copied=std::min<unsigned>(journalCount,trace->maxEvents-trace->events);
    std::memcpy(events+trace->events,journalEvents,copied*sizeof(Event));
    trace->events+=copied;trace->reserved=journalDropped+journalCount-copied;
  }
  qdvd_mailbox.address=reinterpret_cast<Word>(output);""")
    p.write_text(s, encoding="utf-8", newline="\n")

    p = overlay / "qcut.hpp"
    s = once(p.read_text(), "bool queryDeferred();", """bool queryDeferred();
bool journalWindow();
void rankEvent(unsigned,unsigned,unsigned,float,bool);""")
    s = once(s, "    for(unsigned i=0;i<o.splitCount;++i){", """    if(qdvd_game::journalWindow() && o.splitCount){
      unsigned oldest=0;
      for(unsigned i=1;i<o.splitCount;++i)
        if(demandFrame_[o.splits[i].id]<demandFrame_[o.splits[oldest].id])oldest=i;
      for(unsigned i=0;i<o.splitCount;++i){
        if(i>=3 && i!=oldest)continue;
        const auto c=o.splits[i];
        qdvd_game::rankEvent(c.id,demandFrame_[c.id],i,c.priority,
                             classify(v,nodes_[c.id].draw,v.planeMask)>=0);
      }
    }
    for(unsigned i=0;i<o.splitCount;++i){""")
    p.write_text(s, encoding="utf-8", newline="\n")

    p = overlay / "proof.inc"
    s = once(p.read_text(), "struct Price {", """inline unsigned traceKey(QueryKey k){
  return unsigned(k.kind) | (k.source<<3);
}
inline unsigned evalSerial=0,resultEval=0;
struct Price {""")
    s = once(s, "struct ProofEntry { QueryKey", "struct ProofEntry { unsigned eval=0; QueryKey")
    s = once(s, "  bool changed=wrap", """  unsigned part=unsigned(wrap) | ((lastCut!=store.cut.revision())<<1) |
    ((lastSequence!=store.sequence)<<2) | ((lastFault!=faultRevision)<<3) |
    ((lastFrontier!=frontierFirst || lastResident!=unsigned(residentCount) || lastStrip!=unsigned(stripMode))<<4);
  unsigned changedLeases=0;
  bool changed=wrap""")
    s = once(s, "    previousLeases[i]=next;", """    if(old.roles!=next.roles || old.stamp!=next.stamp){
      ++changedLeases;
      part|=((old.roles^next.roles)&7u)<<5;
      if(((old.roles^next.roles)&24u) || old.stamp!=next.stamp)part|=256u;
    }
    previousLeases[i]=next;""")
    s = once(s, "    ++planner_counts::frame.invalidations;", """    journalEvent(76,resourceRevision,part,changedLeases,store.cut.revision());
    ++planner_counts::frame.invalidations;""")
    s = once(s, "struct Journal {", """struct Journal {
  unsigned eval=0,atoms=0,ticks=0;""")
    s = once(s, "inline unsigned planStarted", """inline unsigned journalCursor(){
  return unsigned(journal.phase)|(journal.cursor<<3)|(journal.proof.steps<<12)|
         (unsigned(journal.targetReached)<<20);
}
inline void logAbandon(){
  const unsigned why=unsigned(journal.revision!=resourceRevision) | (unsigned(epoch-journal.lastSeen>1)<<1);
  journalEvent(75,journal.eval,why,journal.atoms,journal.ticks);
}
inline unsigned planStarted""")
    if s.count("journal.active=false;++planner_counts::frame.abandoned;") != 2:
        raise ValueError("Unexpected journal invalidation sites")
    s = s.replace("journal.active=false;++planner_counts::frame.abandoned;",
                  "logAbandon();journal.active=false;++planner_counts::frame.abandoned;")
    s = once(s, "  journal.key=key;", """  journal.eval=++evalSerial;journal.atoms=journal.ticks=0;
  journalEvent(70,journal.eval,key.target,traceKey(key),resourceRevision);
  journal.key=key;""")
    s = once(s, "      ++planner_counts::frame.hits;", "      resultEval=entry.eval;++planner_counts::frame.hits;")
    s = once(s, "  if(owns && journal.active)journal.lastSeen=epoch;", """  bool resume=owns && journal.active;
  if(owns && journal.active)journal.lastSeen=epoch;""")
    s = once(s, "    advanceJournal();", """    if(resume){
      journalEvent(71,journal.eval,journalCursor(),journal.atoms,journal.ticks);
      resume=false;
    }
    advanceJournal();""")
    s = once(s, "sliceTicks+=elapsed;", "sliceTicks+=elapsed;++journal.atoms;journal.ticks+=elapsed;")
    s = once(s, "      victim->key=key;", """      resultEval=victim->eval=journal.eval;
      journalEvent(72,journal.eval,journal.proof.reason|(unsigned(journal.proof.overflow)<<8),
                   journal.atoms,journal.ticks);
      victim->key=key;""")
    s = once(s, "  ++planner_counts::frame.deferred;", """  const unsigned why=unsigned(!owns) | (unsigned(sliceAtoms>=atomLimit)<<1) |
    (unsigned(sliceTicks>=tickLimit)<<2) | (unsigned(sliceAtoms && planner_counts::timer()-planStarted>=211000)<<3);
  journalEvent(73,key.target,traceKey(key),journal.active?journal.eval:0,why);
  if(owns && journal.active)journalEvent(74,journal.eval,journalCursor(),journal.atoms,journal.ticks);
  ++planner_counts::frame.deferred;""")
    s = once(s, "  if(!proof.overflow)return affordable(proof,view);", """  if(!proof.overflow){
    const bool ok=affordable(proof,view);
    if(!deferred)journalEvent(77,key.target,traceKey(key),resultEval,
                         ok?0:(proof.reason?proof.reason:unsigned(terrain_scheduler::Visible)));
    return ok;
  }
  journalEvent(77,key.target,traceKey(key),resultEval,256);""")
    if "exceedsSplitSlots(key.target)" in s:
        s = once(s, "if(key.kind==Query::Split && exceedsSplitSlots(key.target)){",
                 """if(key.kind==Query::Split && exceedsSplitSlots(key.target)){
    journalEvent(82,key.target,traceKey(key),store.cut.stats.wholeCut.bags,maxSlots);""")
    p.write_text(s, encoding="utf-8", newline="\n")

    p = overlay / "transaction.inc"
    s = once(p.read_text(), "    dirtyResources();job.active=true;", """    journalEvent(80,c.parent,unsigned(c.kind),beneficiary,donor);
    dirtyResources();job.active=true;""")
    s = once(s, "      event(1,v.id,s.generation,epoch,", """      journalEvent(81,v.id,s.generation,unsigned(s.state),s.loaded);
      event(1,v.id,s.generation,epoch,""")
    p.write_text(s, encoding="utf-8", newline="\n")
    p = overlay / "qdvd_runtime.hpp"
    s = once(p.read_text(), "  if (trace) {", """  journalEvent(79,epoch,job.active?job.tx.cut.parent:~0u,current.queue,resourceRevision);
  if (trace) {""")
    p.write_text(s, encoding="utf-8", newline="\n")
