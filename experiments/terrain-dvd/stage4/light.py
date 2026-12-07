"""Add per-frame selector and geometry-service counters to timing ELFs."""
import argparse,shutil
from pathlib import Path
from compose4 import once,HERE
def apply(src,out):
    shutil.copytree(src,out,dirs_exist_ok=True)
    if not (out/'planner_counts.hpp').exists():shutil.copy2(HERE/'planner_counts.hpp',out/'planner_counts.hpp')
    if not (src/'proof.inc').exists():
        h=out/'planner_counts.hpp';body=h.read_text();h.write_text(once(body,'struct Service {','struct Exact { Word start=timer(); Exact(){++frame.queries;++frame.misses;} ~Exact(){operation(start);} };\nstruct Service {'),encoding='utf8',newline='\n')
        p=out/'admission.inc';s=p.read_text()
        for sig in ('inline Assessment now(', 'inline bool waitingForFence(', 'inline bool finances('):
            i=s.index('{',s.index(sig))+1
            s=s[:i]+'\n  planner_counts::Exact measured;'+s[i:]
        s=s.replace('if(p==n)return n;n=p;','if(p==n)return n;++planner_counts::frame.steps;n=p;')
        p.write_text(s,encoding='utf8',newline='\n')
    p=out/'transaction.inc';s=p.read_text()
    a=s.index('    while(s.state!=State::Ready');b=s.index('    if(s.state!=State::Ready)return false;',a)
    s=s[:a]+'    { planner_counts::Service ioAndGeometry;\n'+s[a:b]+'    }\n'+s[b:]
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'qdvd_runtime.hpp';s=p.read_text();s=once(s,'  current={}; current.drawHash','  planner_counts::frame={};\n  current={}; current.drawHash')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'qdvd_stats.hpp';s=p.read_text();s=once(s,'#pragma once','#pragma once\n#include "planner_counts.hpp"')
    s=once(s,'inline void startLog(Word count) {','''struct PlannerTail { Word magic=0x34434c50,stride=sizeof(planner_counts::Frame),rows=0,reserved=0; };
inline PlannerTail* plannerTail=nullptr;
inline void startLog(Word count) {''')
    s=once(s,'  output=static_cast<Header*>(std::calloc(1,rowsBytes+traceBytes));','''  const Word lightBytes=(!diagnostics && !longRun)?sizeof(PlannerTail)+sizeof(planner_counts::Frame)*count:0;
  output=static_cast<Header*>(std::calloc(1,rowsBytes+traceBytes+lightBytes));''')
    s=once(s,'  output->magic=','''  if(lightBytes){
    plannerTail=reinterpret_cast<PlannerTail*>(reinterpret_cast<char*>(output)+rowsBytes);
    *plannerTail=PlannerTail{};
  }
  output->magic=''')
    s=once(s,'  s.clock=row; s.q=current;','''  s.clock=row; s.q=current;
  if(plannerTail){reinterpret_cast<planner_counts::Frame*>(plannerTail+1)[frame]=planner_counts::frame;++plannerTail->rows;}''')
    s=once(s,'  asm volatile("" ::: "memory");\n  qdvd_mailbox.state=1;','''  if(plannerTail)qdvd_mailbox.bytes+=sizeof(PlannerTail)+plannerTail->rows*sizeof(planner_counts::Frame);
  asm volatile("" ::: "memory");
  qdvd_mailbox.state=1;''')
    p.write_text(s,encoding='utf8',newline='\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('src',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();apply(a.src,a.out)
