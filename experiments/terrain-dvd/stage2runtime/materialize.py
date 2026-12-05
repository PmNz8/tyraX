"""Materialize the regular terrain overlay from the frozen Q4 implementation."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
BASE=HERE.parent

def put(p,data):
    p.write_text(data,encoding="utf-8",newline="\n")

def once(text,old,new):
    if text.count(old)!=1: raise ValueError(f"Q4 source anchor: {old}")
    return text.replace(old,new)

def generate(out,strip=0,stabilize=0,frontier=1):
    out.mkdir(parents=True,exist_ok=True)
    for name in ("regular_store.hpp","topology.hpp","transaction.inc","bootstrap.inc","qdvd_pages.hpp"):
        shutil.copyfile(HERE/name,out/name)
    shutil.copyfile(BASE/"regular/regular_patterns.hpp",out/"regular_patterns.hpp")
    shutil.copyfile(BASE/"stage2flight/flight_controls.py",out/"flight_controls.py")
    shutil.copyfile(BASE/"stage2flight/survey.hpp",out/"survey.hpp")
    shutil.copyfile(BASE/"disc_guard.py",out/"disc_guard.py")
    overlay=(BASE/"overlay.py").read_text()
    overlay=once(overlay,"    apply_disc_guard(project, outSource)",
                 "    apply_disc_guard(project, outSource)\n    from flight_controls import apply_controls\n    apply_controls(outSource)")
    # The final frame of the hold is a sample even when it is off the regular period.
    put(out/"overlay.py",overlay)
    stats=(BASE/"qdvd_stats.hpp").read_text().replace("8192*sizeof(Event)","24576*sizeof(Event)").replace("0,0,8192,sizeof(Masks)","0,0,24576,sizeof(Masks)")
    put(out/"qdvd_stats.hpp",stats)
    cut=(BASE/"qcut.hpp").read_text()
    cut=cut.replace("namespace qdvd {", """namespace qdvd_game {
bool admissibleMerge(unsigned); bool eligibleSplit(unsigned); unsigned effectiveMask(unsigned); extern bool stripMode;
}
#include "regular_patterns.hpp"
namespace qdvd {""")
    cut=once(cut,"  Statistics stats{};", """  Statistics stats{};
  Change offer(Kind kind,uint32_t parent) const {return change(kind,parent,1);}
  bool wantsSplit(uint32_t n) const {return qualityEpoch_[n]==epoch_ && splitQuality_[n];}""")
    cut=once(cut,"    uint32_t n=nodes_[i].records;\n    return {n/3,n,1,1+(n-1)/l.recordsPerPackage};",
             """    auto p=qregular::pattern(16,qdvd_game::effectiveMask(i),qdvd_game::stripMode);
    return {p.triangles,p.records,1,p.packages};""")
    cut=cut.replace("storage(nodes_[n].records,l)","storage(cost(n,l).records,l)").replace("storage(nodes_[j].records,l)","storage(cost(j,l).records,l)").replace("storage(nodes_[0].records,l)","storage(cost(0,l).records,l)")
    cut=once(cut,"    if (leaf && !wanted) return;","    if ((!leaf && !qdvd_game::admissibleMerge(n)) || (leaf && (!wanted || !qdvd_game::eligibleSplit(n)))) return;")
    cut=once(cut,"    if (!quartet || (o.blockedNode-1)/4==n) return;","    if (!quartet || !qdvd_game::admissibleMerge(n) || (o.blockedNode-1)/4==n) return;")
    cut=once(cut,"const bool memoryFits=stats.publishedStreamBytes", "const bool memoryFits=stats.wholeCut.bags<=52 && stats.publishedStreamBytes")
    put(out/"qcut.hpp",cut)
    runtime=(BASE/"qdvd_runtime.hpp").read_text()
    runtime=runtime.replace('"qdvd_store.hpp"','"regular_store.hpp"')
    runtime=once(runtime,"inline Word pressure=0, activeCount=0, activeNodes[4]{}, activeGen[4]{};","inline Word pressure=0;")
    a=runtime.index("inline bool readCatalog()")
    b=runtime.index("inline qdvd::View makeView")
    runtime=runtime[:a] + f"#define DEFAULT_STRIP {int(strip)}\n#define DEFAULT_STABILIZE {int(stabilize)}\n#define DEFAULT_FRONTIER {int(frontier)}\n" + """#include "transaction.inc"
inline bool admissibleMerge(unsigned id){return id>=frontierFirst && layout.legalMerge(id);}
inline bool eligibleSplit(unsigned id){return epoch>=cooldown[id];}
inline unsigned effectiveMask(unsigned id){return store.cut.isPublished(id)?layout.masks[id]:0;}
#include "bootstrap.inc"
""" + runtime[b:]
    runtime=runtime.replace("else if (profile==1) view.radius=512;","else if (profile==1) view.radius=512;\n  else if(profile==3) view.radius=256;\n  else if(profile==4) view.radius=384;")
    a=runtime.index("inline void clearWork");b=runtime.index("template<class Emit>",a)
    runtime=runtime[:a]+runtime[b:]
    runtime=once(runtime,"  current={}; current.drawHash=2166136261u;","""  current={}; current.drawHash=2166136261u;
  store.disc.poll(false);
  if(trace && observation==0)for(Word id=0;id<store.count;++id)if(store.ready(id)){
    const Slot& s=store.slots[store.find(id)];event(10,id,s.generation,epoch,s.mask);
  }""")
    runtime=once(runtime,"  prepBegin=ticks(); prepare(change);","  prepBegin=ticks(); if(!fixedCut)prepare(change,view);")
    runtime=runtime.replace("current.queue=activeCount;","current.queue=job.active?job.tx.count:0;")
    runtime=runtime.replace("!store.cut.isPublished(s.id)","store.find(s.id)!=int(&s-store.slots)")
    runtime=runtime.replace("for (Word k=0;k<activeCount;++k) mark(4,activeNodes[k]);",
       "if(job.active)for (Word k=0;k<job.tx.count;++k)mark(4,job.tx.variants[k].id);")
    runtime=once(runtime,"  const Word drawStart=ticks();","  const Word drawStart=ticks(); Word triangles=0,packages=0;")
    runtime=once(runtime,"current.records+=n.records; ++current.bags;","""const auto p=qregular::pattern(16,s.mask,stripMode);
    current.records+=p.records;triangles+=p.triangles;packages+=p.packages;++current.bags;""")
    runtime=once(runtime,"  terrain_stage2::row.bags=current.bags;","  terrain_stage2::row.submitted[0]=triangles;terrain_stage2::row.submitted[1]=packages;\n  terrain_stage2::row.bags=current.bags;")
    put(out/"qdvd_runtime.hpp",runtime)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path);p.add_argument("--strip",type=int,choices=(0,1),default=0)
    p.add_argument("--stabilize",type=int,choices=(0,1),default=0)
    p.add_argument("--frontier",type=int,choices=(0,1,2),default=1)
    args=p.parse_args();generate(args.out,args.strip,args.stabilize,args.frontier)

