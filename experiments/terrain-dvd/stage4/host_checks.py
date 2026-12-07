"""Compare certificates with the uncached reference on the same checkpoint states."""
import argparse,csv,gzip,json,os,shutil,subprocess
from pathlib import Path
from compose4 import once
def main(a):
    d=a.out;d.mkdir(parents=True,exist_ok=True)
    for p in a.overlay.iterdir():
        if p.is_file():shutil.copy2(p,d/p.name)
    shutil.copy2(a.host/'host_store.hpp',d/'host_store.hpp')
    p=d/'admission.inc';s=p.read_text();base=(a.control/'admission.inc').read_text()
    l=base.index('inline bool canRecover(');r=base.index('inline Assessment fullSplit',l)
    s=s.replace('if(!canRecover(', 'if(!oracleRecover(')
    s=once(s,'inline Assessment fullSplit',base[l:r].replace('bool canRecover(','bool oracleRecover(')+'inline Assessment fullSplit')
    p.write_text(s)
    p=d/'proof.inc';s=p.read_text();s=once(s,'inline bool checkQuery(', 'inline unsigned audits=0;\ninline bool cachedQuery(')
    at=s.index('inline bool splitFits(')
    s=s[:at]+'''inline bool checkQuery(QueryKey k,const qdvd::View& v){
  const bool cached=cachedQuery(k,v);
  bool ref=false;
  if(k.kind==Query::Waiting)ref=referenceWaiting(k.target,v);
  else if(k.kind==Query::Funding)ref=referenceFinances(k.source,k.target,v);
  else ref=!now(store.cut.offer(k.kind==Query::Split?qdvd::Kind::Split:qdvd::Kind::Merge,k.target),v).reason;
  if(cached!=ref){std::cerr<<"mismatch "<<epoch<<" "<<int(k.kind)<<" "<<k.source<<" "<<k.target<<" "<<cached<<" "<<ref<<std::endl;std::abort();}
  ++audits;return cached;
}
'''+s[at:]
    s=s.replace('inline unsigned audits=0;', 'inline unsigned audits=0,deferredAudits=0;')
    if 'inline bool queryDeferred()' in s:
        s=s.replace('  bool ref=false;', '  if(queryDeferred()){++deferredAudits;return cached;}\n  bool ref=false;')
    p.write_text(s)
    s=a.fixture.read_text()
    s=once(s,'if(f>=600)shift(v,float(f-600)*.5f,0,true);', '''if(f>=600)shift(v,float(f-600)*.5f,0,true);
    if(scenario==6){
      // Speed is below one 32 m leaf per frame. Repeatedly cross a boundary in both directions.
      shift(v,4.f*std::sin(f*.07f),.8f*std::sin(f*.21f),false);
    }
    if(scenario==7){
      const float dy=f<160?f*.5f:(f<320?(320-f)*.5f:0.f);
      v.eye[1]+=dy;v.ahead[1]+=dy;for(auto& p:v.planes)p[3]-=p[1]*dy;
      if(f>=320 && f<520)shift(v,0,0,true);
    }
    if(scenario==8 && f==150){
      for(auto& slot:store.slots)if(slot.state!=State::Empty && store.find(slot.id)!=int(&slot-store.slots)){
        slot.drew=true;slot.lastDraw=epoch;
      }
      dirtyResources();
    }
    if(scenario==9 && f==180){
      unsigned checked=0;
      for(unsigned id=0;id<maxNodes && !checked;++id)if(store.cut.isPublished(id) && id<341){
        const auto c=store.cut.offer(qdvd::Kind::Split,id);
        auto a=now(c,v);if(a.reason)continue;
        const unsigned node=a.tx.variants[0].id;failed[node]=1;++faultRevision;dirtyResources();
        assert(!checkQuery({Query::Split,id,0},v));
        failed[node]=0;++faultRevision;dirtyResources();
        assert(checkQuery({Query::Split,id,0},v));++checked;
      }
    }
''')
    s=once(s,"  return 0;","  std::cout<<audits<<' '<<resourceRevision<<' '<<sizeof(proofCache)<<' '<<sizeof(visibleCache)<<' '<<sizeof(baselineMemory)<<' '<<sizeof(previousLeases)<<' '<<deferredAudits<<std::endl;\n  return 0;")
    (d/'audit.cpp').write_text(s)
    env=dict(os.environ);env['PATH']=str(a.cxx.parent)+os.pathsep+env['PATH']
    exe=d/'audit.exe';subprocess.run([a.cxx,'-O2','-std=c++20','-DSTAGE3_HOST','-DSTAGE3_SERVICE','-I'+str(d),d/'audit.cpp','-o',exe],env=env,check=True)
    result=[]
    for i in range(10):
        out=d/(f'audit-{i}.csv')
        res=subprocess.run([exe,a.index,a.host/'checkpoint.txt',str(i),out],capture_output=True,text=True,env=env)
        if res.returncode:raise RuntimeError((i,res.returncode,res.stderr))
        counts=list(map(int,res.stdout.split()))
        with out.open() as f:rows=list(csv.DictReader(f))
        assert len(rows)==780
        result.append(dict(case=i,exactComparisons=counts[0],resourceRevisions=counts[1],certificateBytes=counts[2],
           visibilityBytes=counts[3],physicalBytes=counts[4],leaseKeyBytes=counts[5],deferredChecks=counts[6],
           last120Surfaces=len({r['signature'] for r in rows[480:600]}),restartPublications=sum(int(r['splits'])+int(r['merges']) for r in rows[600:]),
           changes=sum(int(r['splits'])+int(r['merges']) for r in rows[:600]),maxTriangles=max(map(lambda r:int(r['visible']),rows))))
        with gzip.open(out.with_suffix('.csv.gz'),'wb') as f:f.write(out.read_bytes())
        (d/'audit.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('out','overlay','control','host','index','cxx','fixture'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
