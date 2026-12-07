"""Split resource recovery into resumable per-quartet operations."""
import argparse,shutil
from pathlib import Path
from compose4 import once,HERE
def main(src,out):
    shutil.copytree(src,out,dirs_exist_ok=True);p=out/'proof.inc';s=p.read_text()
    a=s.index('inline void buildCertificate');b=s.index('struct ViewEntry',a)
    s=s[:a]+(HERE/'incremental.inc').read_text()+s[b:]
    s=once(s,'inline bool finances(unsigned source,unsigned target,const qdvd::View& v){return checkQuery({Query::Funding,target,source},v);}', '''inline Certificate fundedProof{};
inline unsigned proofDonor=~0u,proofTarget=~0u;
inline bool finances(unsigned source,unsigned target,const qdvd::View& v){
  QueryKey k{Query::Funding,target,source};
  if(!checkQuery(k,v))return false;
  const auto& proof=certificate(k);
  if(!proof.overflow){fundedProof=proof;proofDonor=source;proofTarget=target;}
  return true;
}''')
    s=once(s,'  const auto& proof=certificate(key);\n  if(proof.overflow){auto a=now(c,view);', '''  const bool paid=c.kind==qdvd::Kind::Merge && c.parent==proofDonor && beneficiary==proofTarget && donor==proofDonor;
  const auto& proof=paid ? fundedProof:certificate(key);
  if(proof.overflow){auto a=now(c,view);''')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'planner_counts.hpp';s=p.read_text();s=once(s,'  Word service=','  Word atoms=0,deferred=0,abandoned=0,continued=0;\n  Word service=')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'admission.inc';s=p.read_text();s=once(s,'inline bool canRecover(','''inline unsigned proofOwner(const regular_dvd::Topology& shape,int x,int z){return shape.owners[z*shape.width+x];}
inline bool canRecover(''');p.write_text(s,encoding='utf8',newline='\n')
    p=out/'qcut.hpp';s=p.read_text();s=once(s,'void newView();','void newView();\nbool queryDeferred();\nqdvd::Change continueJob(const qdvd::View&);')
    s=once(s,'    const unsigned target=qdvd_game::fundedTarget();','''    auto inflight=qdvd_game::continueJob(view);
    if(inflight.kind!=Kind::None)return inflight;
    const unsigned target=qdvd_game::fundedTarget();''')
    s=once(s,'      if(qdvd_game::waitingForFence(target,view))return {};','      if(qdvd_game::queryDeferred() || qdvd_game::waitingForFence(target,view) || qdvd_game::queryDeferred())return {};')
    s=once(s,'    chooseSplits(candidates,view);','    chooseSplits(candidates,view);\n    if(candidates.waiting)return {};')
    s=once(s,'    unsigned splitCount=0,mergeCount=0;','    unsigned splitCount=0,mergeCount=0;\n    bool waiting=false;')
    s=once(s,'      if(!c.flag)++stats.deniedByBudget;', '      if(qdvd_game::queryDeferred()){o.waiting=true;break;}\n      if(!c.flag)++stats.deniedByBudget;')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'transaction.inc';s=p.read_text()
    s=once(s,'inline bool prepare(','''inline qdvd::Change continueJob(const qdvd::View& view){
  if(!job.active || job.tx.cut.revision!=store.cut.revision() || !stillFits(job.tx,view))return {};
  const auto c=job.tx.cut;
  if(c.kind==qdvd::Kind::Split){
    const unsigned goal=beneficiary!=~0u?beneficiary:c.parent;
    if(!store.cut.isPublished(goal) || !store.cut.wantsSplit(goal) || store.cut.stats.overBudget)return {};
  }else if(beneficiary!=~0u && c.parent==donor){
    if(proofDonor!=donor || proofTarget!=beneficiary || !store.cut.isPublished(beneficiary) ||
       !store.cut.wantsSplit(beneficiary) || !affordable(fundedProof,view))return {};
  }else if(store.cut.wantsSplit(c.parent) && !store.cut.stats.overBudget)return {};
  ++planner_counts::frame.continued;
  return store.cut.offer(c.kind,c.parent);
}
inline bool prepare(''')
    a=s.index('  if(job.active && beneficiary');b=s.index('  selected={};',a)
    s=s[:a]+s[b:]
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'qdvd_runtime.hpp';s=p.read_text();s=once(s,'const bool reuse=!changedResource','const bool reuse=!journal.active && !deferredInFrame && !changedResource')
    s=once(s,'  refreshResources();','  refreshResources();\n  const bool previouslyDeferred=deferredInFrame;startSlice();');s=s.replace('!journal.active && !deferredInFrame','!journal.active && !previouslyDeferred')
    p.write_text(s,encoding='utf8',newline='\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.src,a.out)
