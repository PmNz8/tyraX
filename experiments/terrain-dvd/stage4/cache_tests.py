"""Run constant-memory replacement, stale journal and within-cell hysteresis checks."""
import argparse,json,os,subprocess
from pathlib import Path
def main(a):
    a.out.mkdir(parents=True,exist_ok=True);base=Path(__file__).resolve().parents[1]
    src=Path(__file__).with_name('cache_cases.cpp').read_text()
    if 'inline bool queryDeferred()' in (a.overlay/'proof.inc').read_text():
        src=src.replace('checkQuery(', 'settleQuery(')
        k=src.index('int main(');src=src[:k]+'''static bool settleQuery(QueryKey key,const qdvd::View& v){
  // Hold all inputs fixed and run consecutive slices to compare the completed result.
  for(unsigned i=0;i<256;++i){sliceAtoms=sliceTicks=0;bool result=checkQuery(key,v);if(!deferred)return result;}
  std::abort();
}
'''+src[k:]
        anchor='  auto budget=limits.maxTriangles;'
        src=src.replace(anchor,'''  // Keep a half-built split, then invalidate its source without moving the eye.
  ++faultRevision;dirtyResources();refreshResources();startSlice();beginJournal(k);
  assert(journal.active);failed[child]=1;++faultRevision;dirtyResources();
  assert(!settleQuery(k,view));assert(planner_counts::frame.abandoned);
  failed[child]=0;++faultRevision;dirtyResources();assert(settleQuery(k,view));
'''+anchor)
    k=src.index('  std::cout<<planner_counts')
    src=src[:k]+'''  // Probe both actual projected-error hysteresis thresholds without crossing any planar cell.
  const auto& n=nodes[0];const float focus=388;qdvd::View v{};v.focalPx=focus;
  v.eye[0]=(n.traversal[0]+n.traversal[3])/2;v.eye[2]=(n.traversal[2]+n.traversal[5])/2;
  const float enter=n.error*focus/(limits.errorPx*limits.splitScale);
  const float leave=n.error*focus/(limits.errorPx*limits.mergeScale);
  auto visit=[&](float d){++epoch;v.eye[1]=n.traversal[4]+d;store.cut.plan(v,limits,epoch);return store.cut.wantsSplit(0);};
  assert(!visit(leave+1));assert(!visit(enter+.25f));assert(visit(enter-.25f));
  for(unsigned i=0;i<180;++i)assert(visit(enter+(i%2?.25f:-.25f)));
  assert(!visit(leave+.25f));assert(!visit(leave-.25f));assert(visit(enter-.25f));
  std::cout<<"Hysteresis distances "<<enter<<", "<<leave<<" m. ";
'''+src[k:]
    f=a.out/'cache.cpp';f.write_text(src);env=dict(os.environ);env['PATH']=str(a.cxx.parent)+os.pathsep+env['PATH']
    exe=a.out/'cache.exe';subprocess.run([a.cxx,'-O2','-std=c++20','-DSTAGE3_HOST','-DSTAGE3_SERVICE','-I'+str(a.host),
       '-I'+str(a.overlay),'-I'+str(base/'stage3'),f,'-o',exe],env=env,check=True)
    out=subprocess.check_output([exe,a.index],env=env,text=True)
    (a.out/'cache.json').write_text(json.dumps(dict(passed=True,output=out.strip()),indent=2));print(out)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('out','host','overlay','index','cxx'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
