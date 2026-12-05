"""Generate S1 from the verified R16 overlay and pin the files used by the build."""
import argparse,hashlib,json,shutil
from pathlib import Path
from trace_overlay import generate,hold_route,once,put
HERE=Path(__file__).parent

def make(out,variant):
    generate(out)
    hold_route(out)
    for name in ('capacity.hpp','admission.inc'):
        shutil.copyfile(HERE/name,out/name)
    p=out/'qcut.hpp';s=p.read_text()
    s=once(s,'struct Statistics {','''} // namespace qdvd
namespace qdvd_game {
bool splitFits(unsigned,const qdvd::View&);
bool mergeFits(unsigned,const qdvd::View&);
bool finances(unsigned,unsigned,const qdvd::View&);
void funding(unsigned,unsigned);
unsigned fundedTarget();
bool waitingForFence(unsigned,const qdvd::View&);
}
namespace qdvd {
struct Statistics {''')
    a=s.index('      const bool geometryFits=');b=s.index('        if (rank>o.blockedPriority)',a)
    s=s[:a]+'''      const bool geometryFits=l.fits(stats.visible-parent+children);
      if (!qdvd_game::splitFits(n,v)) {
        if (!geometryFits) ++stats.deniedByBudget;
        else ++stats.deniedByMemory;
'''+s[b:]
    a=s.index('    Cost old{};',s.index('  void fundedMerge'));b=s.index('    best=change',a)
    s=s[:a]+"    if (!qdvd_game::finances(n,o.blockedNode,v)) return;\n"+s[b:]
    s=once(s,'    if (!useful) return;','    if (!useful || !qdvd_game::mergeFits(n,v)) return;')
    s=once(s,'if (trade.kind!=Kind::None) return trade;',
        'if (trade.kind!=Kind::None) {qdvd_game::funding(trade.parent,candidates.blockedNode);return trade;}')
    # A previously funded split gets its released capacity first, through the same admission.
    hook='    if (stats.overBudget) {'
    s=once(s,hook,'''    const unsigned target=qdvd_game::fundedTarget();
    if(target<count_ && isPublished(target) && wantsSplit(target)){
      if(qdvd_game::splitFits(target,view))return change(Kind::Split,target,1);
      if(qdvd_game::waitingForFence(target,view))return {};
    }
'''+hook)
    put(p,s)
    p=out/'transaction.inc';s=p.read_text()
    a=s.index('inline bool admit(');b=s.index('inline bool prepare(',a)
    s=s[:a]+'''#include "admission.inc"
inline unsigned fundedTarget(){return beneficiary;}
'''+s[b:]
    s=once(s,'  if(c.kind==qdvd::Kind::Split) {','''  if(!boot && beneficiary!=~0u){
    if(!store.cut.isPublished(beneficiary) || !store.cut.wantsSplit(beneficiary) ||
       (c.kind!=qdvd::Kind::None && c.parent!=beneficiary && c.parent!=donor)){
      event(53,beneficiary,donor,epoch,1);beneficiary=donor=~0u;
    }
  }
  if(c.kind==qdvd::Kind::Split) {''')
    s=once(s,'if(!layout.propose(c,job.tx) || (!boot && !admit(job.tx,view)))',
        'if(!layout.propose(c,job.tx) || (!boot && now(c,view).reason))')
    s=once(s,'    for(Word j=0;j<job.tx.count;++j){','''    // Pin exact cache hits up front so an earlier miss cannot evict a later hit.
    for(Word j=0;j<job.tx.count;++j){
      auto v=job.tx.variants[j];int i=store.findVariant(v.id,v.mask);
      if(i>=0){store.slots[i].held=true;job.slot[j]=i;}
    }
    for(Word j=0;j<job.tx.count;++j){''')
    s=once(s,'if(!boot && !admit(job.tx,view))','if(!boot && now(c,view).reason)')
    s=once(s,'  clearWork();return true;','''  if(c.kind==qdvd::Kind::Split && c.parent==beneficiary){
    event(53,beneficiary,donor,epoch,0);beneficiary=donor=~0u;
  }
  clearWork();return true;''')
    s=once(s,'if(n!=c.parent)c=store.cut.offer(qdvd::Kind::Split,n);',
      'if(n!=c.parent){beneficiary=c.parent; donor=n; c=store.cut.offer(qdvd::Kind::Split,n);}')
    put(p,s)
    p=out/'qdvd_runtime.hpp'
    put(p,once(p.read_text(),'const bool reuse=sameView && !pressure','const bool reuse=sameView && beneficiary==~0u && !pressure'))
    p=out/'regular_store.hpp';put(p,once(p.read_text(),'#include "qcut.hpp"','#include "capacity.hpp"\n#include "qcut.hpp"'))
    if variant in ('S2','S3'):
        from service import apply,ready_fixture
        apply(out,variant);ready_fixture(out)
    # All overlay sources, including .inc and the frozen materializer, are LF reproducible.
    for path in out.iterdir():
        if path.is_file():put(path,path.read_text(encoding='utf8'))
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file() and p.suffix!='.json'}
    (out/'materialized.json').write_text(json.dumps(manifest,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);p.add_argument('--variant',default='S1',choices=['S1','S2','S3'])
    a=p.parse_args();make(a.out,a.variant)
