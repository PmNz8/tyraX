"""Compose the Stage 4 selector over the archived S2b or S3b sources."""
import argparse,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
def once(s,a,b):
    if s.count(a)!=1:raise ValueError((s.count(a),a))
    return s.replace(a,b)
def capacity(s):
    a=s.index('    std::array<Extent,N+1> gaps{};');b=s.index('    for(unsigned i=0;i<N;++i){',a)
    helper=s[a:b].replace('    std::array<Extent,N+1> gaps{};','  std::array<Extent,N+1> gaps{};').replace('    unsigned gapCount=1;','  unsigned gapCount=0;\n  bool gapsReady=false;').replace('    gaps[0]={0,arenaBlocks};\n','').replace('    auto occupy=[&](unsigned begin,unsigned length) {','  bool occupy(unsigned begin,unsigned length) {').replace('    };','  }')
    helper+='''
  bool prepareGaps() {
    if(gapsReady)return true;
    gapCount=1;gaps[0]={0,arenaBlocks};
    for(const auto& l:leases)if(l.active && !occupy(l.begin,l.blocks))return false;
    gapsReady=true;return true;
  }
  unsigned largestGap()const {
    unsigned largest=0;
    for(unsigned j=0;j<gapCount;++j)largest=std::max(largest,gaps[j].blocks);
    return largest;
  }
'''
    s=s[:a]+'    if(!prepareGaps()){f.reason|=Arena;return f;}\n'+s[b:]
    s=once(s,'      if(!occupy(l.begin,l.blocks)){f.reason|=Arena;return f;}\n','')
    return once(s,'  // Mirrors the store',helper+'\n  // Mirrors the store')
def rank(s):
    s=once(s,'unsigned fundedTarget();','unsigned fundedTarget();\nvoid newView();')
    s=once(s,'    evaluateDesired(0','    qdvd_game::newView();\n    evaluateDesired(0')
    s=once(s,'    Change split{}, merge{}, pressure{}, secondPressure{};', '''    struct Ranked { unsigned id,order; float priority; bool flag; };
    Ranked splits[96], merges[96];
    unsigned splitCount=0,mergeCount=0;
    Change split{}, merge{}, pressure{}, secondPressure{};''')
    a=s.index('      if (!qdvd_game::splitFits(n,v))');b=s.index('      return;',a)
    s=s[:a]+'''      o.splits[o.splitCount]={n,o.splitCount,rank,geometryFits};++o.splitCount;
'''+s[b:]
    a=s.index('    if (!useful || !qdvd_game::mergeFits');b=s.index('  // A budget trade',a)
    s=s[:a]+'''    if(useful){
      o.merges[o.mergeCount]={n,o.mergeCount,parentNeed,wanted};++o.mergeCount;
    }
  }
  void chooseSplits(Options& o,const View& v){
    std::sort(o.splits,o.splits+o.splitCount,[](auto a,auto b){
      return a.priority!=b.priority ? a.priority>b.priority : a.order<b.order;
    });
    for(unsigned i=0;i<o.splitCount;++i){
      const auto& c=o.splits[i];
      if(qdvd_game::splitFits(c.id,v)){o.split=change(Kind::Split,c.id,c.priority);break;}
      if(!c.flag)++stats.deniedByBudget;else ++stats.deniedByMemory;
      if(o.blockedPriority==0){o.blockedPriority=c.priority;o.blockedNode=c.id;}
    }
  }
  void chooseMerges(Options& o,const View& v,bool pressure){
    std::sort(o.merges,o.merges+o.mergeCount,[](auto a,auto b){
      return a.priority!=b.priority ? a.priority<b.priority : a.order<b.order;
    });
    for(unsigned i=0;i<o.mergeCount;++i){
      const auto& c=o.merges[i];
      if((c.flag && (!pressure || o.secondPressure.kind!=Kind::None)) || !qdvd_game::mergeFits(c.id,v))continue;
      auto choice=change(Kind::Merge,c.id,1.f/(1.f+c.priority));
      if(o.pressure.kind==Kind::None){o.pressure=choice;o.pressureError=c.priority;}
      else if(o.secondPressure.kind==Kind::None){o.secondPressure=choice;o.secondError=c.priority;}
      if(!c.flag && o.merge.kind==Kind::None)o.merge=choice;
      if(o.merge.kind!=Kind::None && (!pressure || o.secondPressure.kind!=Kind::None))break;
      if(stats.overBudget && o.pressure.kind!=Kind::None)break;
    }
  }
'''+s[b:]
    s=once(s,'    if (stats.overBudget) {','    if(stats.overBudget || memoryPressure) chooseMerges(candidates,view,true);\n    if (stats.overBudget) {')
    s=once(s,'    if(candidates.blockedPriority>0 && candidates.blockedPriority>1.34f*candidates.split.priority){','''    chooseSplits(candidates,view);
    const bool triedFunding=candidates.blockedPriority>0 && candidates.blockedPriority>1.34f*candidates.split.priority;
    if(triedFunding){''')
    s=once(s,'    if (candidates.merge.kind!=Kind::None) return candidates.merge;\n    if (candidates.blockedPriority>0)', '    chooseMerges(candidates,view,false);\n    if (candidates.merge.kind!=Kind::None) return candidates.merge;\n    if (!triedFunding && candidates.blockedPriority>0)')
    return s
def apply(src,out):
    shutil.copytree(src,out,dirs_exist_ok=True)
    for n in ('proof.inc','planner_counts.hpp'):shutil.copy2(HERE/n,out/n)
    for name,func in [('capacity.hpp',capacity),('qcut.hpp',rank)]:
        p=out/name;p.write_text(func(p.read_text()),encoding='utf8',newline='\n')
    p=out/'topology.hpp';s=p.read_text()
    # Compute the level directly from breadth-first Morton IDs. The cheap size-only
    # path is used for every neighbor test and needs no coordinate deinterleaving.
    s=once(s,'inline Tile tile(','''inline int tileSize(unsigned id,int width) {
  return width >> ((31-__builtin_clz(3u*id+1u))/2);
}
inline Tile tile(''')
    s=s.replace('tile(other,width).size','tileSize(other,width)').replace('tile(owners[z*width+x],width).size','tileSize(owners[z*width+x],width)').replace('tile(neighbor,width).size','tileSize(neighbor,width)')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'admission.inc';s=p.read_text()
    s=once(s,'  for(const auto& l:memory.leases){','  const unsigned contiguous=memory.largestGap();\n  for(const auto& l:memory.leases){')
    s=once(s,'    auto future=memory;int ids[12]{};', '''    unsigned worstBlocks=0;
    for(unsigned j=0;j<tx.count;++j)worstBlocks+=slotBlocks(tx.variants[j].mask);
    // A matching lease consumes at most one descriptor too. Eviction only
    // extends free space. One contiguous span covers even an all-miss group.
    if(leaves+1+tx.count<=maxSlots && contiguous>=worstBlocks)continue;
    auto future=memory;int ids[12]{};''')
    s=s.replace('bool waitingForFence(','bool referenceWaiting(').replace('bool finances(','bool referenceFinances(')
    for old in ('bool mergeFits(','bool splitFits('):
        a=s.index('inline '+old);b=s.index('\n}',a)+2;s=s[:a]+s[b:]
    s+='\n#include "proof.inc"\n'
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'transaction.inc';s=p.read_text()
    s=once(s,'    auto a=now(c,view);\n    if(!a.reason){selected=a.tx.cut;approved=a.tx;}','    if(approve(c,view,approved))selected=approved.cut;')
    s=s.replace('clearWork(bool cancelled=false) {','clearWork(bool cancelled=false) {\n  dirtyResources();')
    s='inline void dirtyResources();\n'+s
    s=once(s,'failed[v.id]=1;clearWork(true);','failed[v.id]=1;++faultRevision;clearWork(true);')
    s=once(s,'    job.active=true;std::fill_n','    dirtyResources();job.active=true;std::fill_n')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'regular_store.hpp';s=p.read_text();p.write_text(once(s,'#include "capacity.hpp"','#include "planner_counts.hpp"\n#include "capacity.hpp"'),encoding='utf8',newline='\n')
    p=out/'qdvd_runtime.hpp';s=p.read_text()
    s=once(s,'  const bool sameView=', '''  static Word previousResource=0;
  refreshResources();
  const bool changedResource=resourceRevision!=previousResource;
  const bool sameView=''')
    s=once(s,'const bool reuse=sameView','const bool reuse=!changedResource && sameView')
    s=once(s,'    previousChange=store.cut.plan','''    planner_counts::frame.initial=lastPlan==0;
    planner_counts::frame.topology=previousRevision!=store.cut.revision();
    planner_counts::frame.view=!sameView;
    planner_counts::frame.resource=changedResource;
    planner_counts::frame.refresh=epoch-lastPlan>=16;
    previousResource=resourceRevision;
    previousChange=store.cut.plan''')
    s=once(s,'  const auto change=selectWork','  planner_counts::frame.reused=reuse;\n  const auto change=selectWork')
    p.write_text(s,encoding='utf8',newline='\n')
    (out/'materialized.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir()) if p.is_file() and p.suffix!='.json'},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('src',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();apply(a.src,a.out)
