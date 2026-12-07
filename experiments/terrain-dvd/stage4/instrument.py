"""Compose the bounded EE selector profiler over an exact restored overlay."""
import argparse, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
def once(s,anchor,replacement):
    if s.count(anchor)!=1: raise ValueError(('anchor count',s.count(anchor),anchor))
    return s.replace(anchor,replacement)
def body(s,sign,name,extra=''):
    pos=s.index('{',s.index(sign))+1
    return s[:pos]+'\n    planner_probe::Scope scope(planner_probe::'+name+');'+extra+s[pos:]
def main(src,out):
    shutil.copytree(src,out,dirs_exist_ok=True)
    shutil.copy2(HERE/'profile.hpp',out/'profile.hpp')
    for name in ('qcut.hpp','capacity.hpp','admission.inc','transaction.inc','qdvd_runtime.hpp','qdvd_stats.hpp'):
        p=out/name;s=p.read_text()
        if name in ('qcut.hpp','capacity.hpp','qdvd_stats.hpp'):s=once(s,'#pragma once','#pragma once\n#include "profile.hpp"')
        if name=='qcut.hpp':
            s=body(s,'  Change plan(','Plan')
            for call,reg in [('evaluateDesired(0','Desired'),('tally(0','Tally'),('inspect(0','Inspect')]:
                pos=s.index('    '+call);end=s.index(';',pos)+1
                s=s[:pos]+'    { planner_probe::Scope stage(planner_probe::'+reg+'); '+s[pos:end]+' }'+s[end:]
            s=s.replace('      fundedMerge(0,view,limits,','      planner_probe::Scope search(planner_probe::FundingSearch);\n      fundedMerge(0,view,limits,')
        if name=='capacity.hpp':
            s=body(s,'  Footprint acquire(','Acquire')
            a=s.index('    for(unsigned i=0;i<N;++i){');b=s.index('    for(unsigned j=0;j<tx.count',a)
            s=s[:a]+'    { planner_probe::Scope gapsMeter(planner_probe::Gaps);\n'+s[a:b]+'    }\n'+s[b:]
        if name=='admission.inc':
            for sign,reg in [('Capacity physical(','Physical'),('unsigned dependency(','Dependency'),('Assessment assess(','Assess'),('bool canRecover(','Recover'),('Assessment fullSplit(','FullSplit'),('Assessment now(','Now'),('bool mergeFits(','MergeFits'),('bool splitFits(','SplitFits'),('bool finances(','Finance')]:
                s=body(s,sign,reg,'\n    planner_probe::candidate(unsigned(c.kind),c.parent);' if reg=='Now' else '')
            s=once(s,'if(p==n)return n;n=p;', 'if(p==n)return n;if(planner_probe::active)++planner_probe::active->dependencies;n=p;')
            for old in ('auto shape=initial','auto future=memory','auto checked=memory','auto shape=start','auto shape=layout','    checked=memory'):
                left,right=old.rsplit('=',1);s=once(s,old,left+'=planner_probe::copy('+right+')')
        if name=='transaction.inc':
            for sign,reg in [('qdvd::Change selectWork(','SelectWork'),('bool stillFits(','FinalCheck'),('bool prepare(','Prepare')]:s=body(s,sign,reg)
        if name=='qdvd_runtime.hpp':
            s=once(s,'  const Word begin=ticks();','  planner_probe::begin(observation);\n  const Word begin=ticks();')
        if name=='qdvd_stats.hpp':
            s=once(s,'std::calloc(1,rowsBytes+traceBytes)','std::calloc(1,rowsBytes+traceBytes+sizeof(planner_probe::Trace))')
            s=once(s,'  asm volatile("" ::: "memory");\n  qdvd_mailbox.state=1;', '''  auto tail=reinterpret_cast<unsigned char*>(output)+qdvd_mailbox.bytes;
  std::memcpy(tail,&planner_probe::trace,sizeof(planner_probe::Trace));
  qdvd_mailbox.bytes+=sizeof(planner_probe::Trace);
  asm volatile("" ::: "memory");
  qdvd_mailbox.state=1;''')
        p.write_text(s,encoding='utf-8',newline='\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('src',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();main(a.src,a.out)
