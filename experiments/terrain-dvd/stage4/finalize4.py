"""Account for ranking in the slice deadline and overlap the next admitted optical page."""
import argparse,shutil
from pathlib import Path
from compose4 import once
def main(src,out):
    shutil.copytree(src,out,dirs_exist_ok=True)
    p=out/'qcut.hpp';s=p.read_text()
    s=once(s,'    qdvd_game::newView();','    planningFrame_=frame;\n    qdvd_game::newView();')
    s=once(s,'  Change lastOffer_{};','  Change lastOffer_{};\n  uint32_t planningFrame_=0;')
    a=s.index('    Options candidates{};');b=s.index('    const unsigned target=',a)
    s=s[:a]+'''    auto inflight=qdvd_game::continueJob(view);
    if(inflight.kind!=Kind::None)return inflight;
    Options candidates{};
    inspect(0,view,limits,frame,static_cast<int>(view.planeMask),candidates);
'''+s[b:]
    s=once(s,'    if (state_[n]==Leaf) {\n      const Cost c=', '''    if (state_[n]==Leaf) {
      if(hasChildren(n) && wantsSplit(n) && qdvd_game::eligibleSplit(n)){
        if(lastDemandEpoch_[n]!=epoch_-1)demandFrame_[n]=planningFrame_;
        lastDemandEpoch_[n]=epoch_;
      }
      const Cost c=''')
    s=once(s,'      if (lastDemandEpoch_[n]!=epoch_-1) demandFrame_[n]=frame;\n      lastDemandEpoch_[n]=epoch_;\n','')
    s=once(s,'    uint32_t incoming=0;\n','')
    s=once(s,'      incoming+=storage(cost(j,l).records,l);\n','')
    s=once(s,'storage(cost(n,l).records,l)','storage(c.records,l)')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'proof.inc';s=p.read_text()
    s=once(s,'inline unsigned sliceFrame=', 'inline unsigned planStarted=0;\ninline unsigned sliceFrame=')
    s=once(s,'while(owns && sliceAtoms<atomLimit && sliceTicks<tickLimit){','''while(owns && sliceAtoms<atomLimit && sliceTicks<tickLimit &&
        (sliceAtoms==0 || planner_counts::timer()-planStarted<211000)){''')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'proof.inc';s=p.read_text()
    s=once(s,'inline unsigned proofDonor=~0u,proofTarget=~0u;', 'inline unsigned proofDonor=~0u,proofTarget=~0u,proofResources=0,proofCut=0,proofFault=0;')
    s=once(s,'proofDonor=source;proofTarget=target;', 'proofDonor=source;proofTarget=target;proofResources=resourceRevision;proofCut=store.cut.revision();proofFault=faultRevision;')
    s=once(s,'  const bool paid=c.kind==qdvd::Kind::Merge && c.parent==proofDonor && beneficiary==proofTarget && donor==proofDonor;', """  refreshResources();
  const bool paid=c.kind==qdvd::Kind::Merge && c.parent==donor && beneficiary!=~0u;
  if(paid && (c.parent!=proofDonor || beneficiary!=proofTarget || proofResources!=resourceRevision)){
    if(!finances(c.parent,beneficiary,view))return false;
  }""")
    s=once(s,'  if(!proof.overflow){fundedProof=proof;', '  {fundedProof=proof;')
    s=once(s,'  if(proof.overflow){auto a=now(c,view);', '  if(proof.overflow){if(paid && !referenceFinances(donor,beneficiary,view))return false;auto a=now(c,view);')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'qdvd_runtime.hpp';s=p.read_text()
    s=once(s,'  const Word begin=ticks();','  const Word begin=ticks();\n  planStarted=begin;')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'qdvd_pages.hpp';s=p.read_text()
    s=once(s,'  Result lookup(Word offset,','''  void prefetch(Word offset){
    if(active>=0 || offset>=length)return;
    const Word base=offset/pageBytes*pageBytes;
    if(base==failedPage || tag[0]==base || tag[1]==base)return;
    const unsigned char* bytes=nullptr;Word available=0;
    lookup(offset,bytes,available,false);
  }
  Result lookup(Word offset,''')
    p.write_text(s,encoding='utf8',newline='\n')
    p=out/'transaction.inc';s=p.read_text()
    s=once(s,'if(proofDonor!=donor || proofTarget!=beneficiary', 'if(proofCut!=store.cut.revision() || proofFault!=faultRevision || proofDonor!=donor || proofTarget!=beneficiary')
    s=once(s,'!affordable(fundedProof,view)', '!(fundedProof.overflow?referenceFinances(donor,beneficiary,view):affordable(fundedProof,view))')
    s=once(s,'    while(s.state!=State::Ready', '''#ifndef STAGE3_HOST
    // The current grid has passed its CRC and is already owned by this lease.
    // Seek the first still-unread member of this same approved transaction.
    if(!boot && s.state==State::Expanding && s.loaded==store.nodes[v.id].bytes){
      for(Word next=j+1;next<job.tx.count;++next){
        const auto& pending=store.slots[job.slot[next]];
        const auto& node=store.nodes[pending.id];
        if(pending.loaded>=node.bytes)continue;
        requestNode=pending.id;requestGen=pending.generation;
        store.disc.prefetch(node.offset+pending.loaded);break;
      }
    }
#endif
    while(s.state!=State::Ready''')
    p.write_text(s,encoding='utf8',newline='\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.src,a.out)
