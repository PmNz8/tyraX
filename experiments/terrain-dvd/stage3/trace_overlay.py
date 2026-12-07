"""Attach a bounded post-run decision witness to the frozen Q2 overlay."""
import argparse
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "stage2runtime"))
from materialize import generate, once, put


def instrument(out):
    path = out / "qcut.hpp"
    s = path.read_text()
    s = once(s, "bool admissibleMerge(unsigned);", "void decision(unsigned,unsigned,unsigned,unsigned,unsigned); bool admissibleMerge(unsigned);")
    hook = "    if (stats.overBudget) {"
    s = once(s, hook, """    qdvd_game::decision(40,candidates.split.parent,candidates.blockedNode,
        candidates.pressure.parent,candidates.merge.kind!=Kind::None ? candidates.merge.parent : ~0u);
    qdvd_game::decision(41,stats.wholeCut.bags,stats.visible.triangles,stats.deniedByMemory,stats.deniedByBudget);
""" + hook)
    def tagged(old, reason):
        nonlocal s
        pre, ret = old.split("return ")
        name = ret.rstrip(";")
        s = once(s, old, pre+"{ qdvd_game::decision(42,"+str(reason)+","+name+".parent,candidates.blockedNode,stats.publishedStreamBytes); return "+ret+" }")
    tagged("if (candidates.pressure.kind!=Kind::None) return candidates.pressure;",1)
    s=s.replace("if (candidates.merge.kind!=Kind::None) return candidates.merge;",
                "if (candidates.merge.kind!=Kind::None) {qdvd_game::decision(42,2,candidates.merge.parent,candidates.blockedNode,stats.publishedStreamBytes); return candidates.merge;}")
    tagged("if (trade.kind!=Kind::None && need<lastOffer_.priority*0.75f) return trade;",3)
    tagged("if (trade.kind!=Kind::None) return trade;",4)
    s=once(s,"lastOffer_=candidates.split; return lastOffer_;","lastOffer_=candidates.split; qdvd_game::decision(42,5,lastOffer_.parent,candidates.blockedNode,stats.publishedStreamBytes); return lastOffer_;")
    put(path,s)
    path=out/"qdvd_runtime.hpp"
    s=path.read_text()
    hook="inline qdvd::View makeView"
    s=once(s,hook,'''inline bool witnessFrame() {return trace && observation>=1319 && observation<=1327;}
inline void decision(unsigned kind,unsigned a,unsigned b,unsigned c,unsigned d) {
  if(witnessFrame())event(kind,a,b,c,d);
}
inline void witnessBefore(const qdvd::View& v) {
  if(!witnessFrame())return;
  for(unsigned i=0;i<sizeof(v)/4;++i){unsigned word;std::memcpy(&word,reinterpret_cast<const char*>(&v)+4*i,4);event(43,i,word,0,0);}
  for(unsigned i=0;i<maxSlots;++i) {
    auto& s=store.slots[i];if(s.state==State::Empty)continue;
    unsigned roles=(store.find(s.id)==int(i))|(s.id==0?2:0)|(s.held?4:0)|(s.drew&&epoch-s.lastDraw<2?8:0);
    event(44,i,s.id,(s.mask<<16)|roles,(s.blocks<<16)|(s.start/blockRecords));
    event(45,i,s.generation,s.birth,s.lastDraw);
  }
  event(46,epoch,pressure,limits.maxTriangles,unsigned(limits.errorPx*1000));
}
''' + hook)
    s=once(s,"  static qdvd::View previousView{};","  witnessBefore(view);\n  static qdvd::View previousView{};")
    put(path,s)
    path=out/"transaction.inc"
    s=path.read_text()
    s=once(s,"    job.active=true;",'''    if(witnessFrame())for(Word j=0;j<job.tx.count;++j)event(47,c.parent,j,job.tx.variants[j].id,job.tx.variants[j].mask);
    job.active=true;''')
    put(path,s)
    path=out/"regular_store.hpp"
    put(path,once(path.read_text(),"inline bool stripMode=false;","inline bool witnessFrame();\ninline bool stripMode=false;"))


def hold_route(out):
    path=out/"qdvd_stats.hpp"
    s=path.read_text()
    old="const unsigned advance=frame<120 ? 0 : std::min(frame-120,1200u);"
    put(path,once(s,old,"""// The extra 2040-frame diagnostic replays the original approach, holds
  // f1320..1919 and flies on for 120 frames. Ordinary replay is unchanged.
  const unsigned advance=(capacity==2040 && frame>=1920) ? 1201+(frame-1920) :
      (frame<120 ? 0 : std::min(frame-120,1200u));"""))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    generate(a.out)
    hold_route(a.out)
    instrument(a.out)
