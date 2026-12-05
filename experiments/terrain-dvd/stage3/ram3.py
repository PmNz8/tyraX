"""Materialize the sparse Stage 2 RAM observer with slot and nested-stack high-water counters."""
import argparse,shutil
from pathlib import Path
from trace_overlay import once,put
BASE=Path(__file__).resolve().parents[1]
def main(a):
    scripts=a.out/'stage2ram';scripts.mkdir(parents=True,exist_ok=True)
    for name in ('build_cache.py','arena_fields.py','arena.inc','observer_overlay.py','run.py','decode.py','ledger.py'):
        shutil.copyfile(BASE/'stage2ram'/name,scripts/name)
    writer=a.out/'stage2runtime';writer.mkdir(exist_ok=True)
    shutil.copyfile(BASE/'stage2runtime/disc_cached.py',writer/'disc_cached.py')
    p=scripts/'arena_fields.py';put(p,p.read_text()+"\nFIELDS += ['slotHigh','nestedStackHigh','observedSlotLive']\n")
    p=scripts/'arena.inc';s=p.read_text();put(p,s[:s.rindex('}')]+'''  out[16]=q3profile::slotHigh;out[17]=q3profile::nestedHigh;out[18]=q3profile::used;
}
''')
    p=scripts/'build_cache.py';s=p.read_text().replace('unsigned arena[16]={};','unsigned arena[19]={};');put(p,s)
    p=scripts/'ledger.py';s=p.read_text()
    s=once(s,'for arm in ("long-list","long-strip"):', 'for arm in ("long-strip",):')
    s=s.replace('"qdvd_game::","qregular::","qdvd::","regular_dvd::"', '"qdvd_game::","qregular::","qdvd::","regular_dvd::","terrain_scheduler::"')
    s=once(s,'r["slotUse"]<=64','r["slotUse"]<=a.slots')
    s=once(s,'    paired(p.parse_args())', '    p.add_argument("--slots",type=int,choices=(64,96),default=96)\n    paired(p.parse_args())')
    put(p,s)
    out=a.out/a.variant
    shutil.copytree(a.overlay,out,dirs_exist_ok=True)
    put(out/'ram_stack.hpp','''#pragma once
#include <algorithm>
namespace q3profile {
inline unsigned base=0,nestedHigh=0,used=0,slotHigh=0;
inline unsigned sp(){unsigned value;asm volatile("move %0,$sp":"=r"(value));return value;}
inline void mark(){unsigned here=sp();if(base>=here)nestedHigh=std::max(nestedHigh,base-here);}
}
''')
    p=out/'qdvd_runtime.hpp';put(p,once(p.read_text(),'  const Word begin=ticks();','  q3profile::base=q3profile::sp();\n  const Word begin=ticks();'))
    p=out/'capacity.hpp';s=once(p.read_text(),'#include <algorithm>','#include <algorithm>\n#include "ram_stack.hpp"')
    put(p,once(s,'    Footprint f{};','    q3profile::mark(); Footprint f{};'))
    p=out/'regular_store.hpp';s=once(p.read_text(),'    live+=blocks*blockRecords*32;','    ++q3profile::used;q3profile::slotHigh=std::max(q3profile::used,q3profile::slotHigh);\n    live+=blocks*blockRecords*32;')
    put(p,once(s,'    live-=s.blocks*blockRecords*32;','    --q3profile::used;\n    live-=s.blocks*blockRecords*32;'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('overlay','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--variant',required=True);main(p.parse_args())
