"""Check actual transaction fault exits and large-world metadata and address invariants."""
import argparse, csv, gzip, hashlib, json, math, os, subprocess
from pathlib import Path
from trace_overlay import put, once
BASE=Path(__file__).parent
def run(a):
    a.out.mkdir(exist_ok=True,parents=True)
    env=dict(os.environ);env['PATH']=str(a.cxx.parent)+os.pathsep+env['PATH']
    # Put the tested checkpoint harness in the scratch include directory so the fatal
    # guest callback can throw a typed host sentinel. The production transaction stays intact.
    src=(BASE/'host_fixture.cpp').read_text().replace('std::cerr<<"invariant "<<code<<"\\n";std::abort();','throw code;')
    put(a.out/'host_fixture.cpp',src)
    s=(BASE/'lease_cases.cpp').read_text()
    s=once(s,'  --store.slots[changed].generation;', '''  unsigned failures=0;
  try{prepare(c,v,true);}catch(unsigned code){assert(code==22);++failures;}
  --store.slots[changed].generation;
  store.slots[changed].mask^=1;
  try{prepare(c,v,true);}catch(unsigned code){assert(code==22);++failures;}
  store.slots[changed].mask=savedMask;
  assert(failures==2 && check()==1);
''')
    put(a.out/'lease_cases.cpp',s)
    exe=a.out/'lease_cases.exe'
    subprocess.run([str(a.cxx),'-std=c++20','-O2','-DSTAGE3_HOST','-DSTAGE3_SERVICE','-I'+str(a.host),'-I'+str(a.overlay),
          str(a.out/'lease_cases.cpp'),'-o',str(exe)],check=True,env=env)
    result=subprocess.check_output([exe,a.index],env=env,text=True)
    # Independent verifier can visit the whole logical catalogue outside the planner.
    # Check analytic interval containment and error monotonicity on all 87,380 edges.
    def bounds(id):
        x=z=lev=0
        while id:
            id,q=divmod(id-1,4);x|=(q&1)<<lev;z|=(q>>1)<<lev;lev+=1
        span=8192/(1<<lev);x=-4096+x*span;z=-4096+z*span
        h=12*math.sin((x+span/2)/900)+8*math.sin((z+span/2)/650)
        spread=(12/900+8/650)*span/2+.001
        rough=x+span>=-8192*.12 and x<=8192*.27 and z+span>=-8192*.31 and z<=8192*.18
        return max(-20,h-spread),min(20,h+spread),span*(.03 if rough else .004)
    for i in range(1,87381):
        l,h,e=bounds(i);pl,ph,pe=bounds((i-1)//4);assert pl<=l+1e-8 and h<=ph+1e-8 and pe>=e
    s=(BASE/'scale_fixture.cpp').read_text()
    lo=s.index('  std::ofstream out(argv[5]);');hi=s.index('  terrain_scheduler::Capacity<64> bad',lo)
    s=s[:lo]+'''  for(unsigned r:{4000u,4096u})for(float agl:{30.f,500.f}){
    auto range=camera(0,agl,float(r));float x=range.eye[0]+r-.5f,z=range.eye[2],y=scale::height(x,z);
    float box[]={x,y,z,x,y,z};assert(qdvd::classify(range,box,range.planeMask)>=0);
    box[0]=box[3]=x+1;assert(qdvd::classify(range,box,range.planeMask)<0);
  }
  qdvd::View v{};unsigned last=0;
  for(unsigned level=0;level<8;++level){auto c=store.cut.offer(qdvd::Kind::Split,last);
    assert(prepare(c,v,true));last=last*4+4;++epoch;}
  assert(last==87380 && layout.ownerAt(255,255)==last && store.cut.isPublished(last));
  std::map<unsigned,unsigned> leaves;
  for(auto& slot:store.slots)if(slot.state!=State::Empty && store.find(slot.id)==int(&slot-store.slots)) leaves.emplace(slot.id,slot.mask);
  verify(leaves);
'''+s[hi:]
    put(a.out/'corner.cpp',s);corner=a.out/'corner.exe'
    subprocess.run([str(a.cxx),'-std=c++20','-O2','-DSTAGE3_HOST','-DSTAGE3_SERVICE','-I'+str(a.scale/'include'),str(a.out/'corner.cpp'),'-o',str(corner)],check=True,env=env)
    negative=subprocess.check_output([corner,'8192','4096','30','0','unused'],env=env,text=True).strip()
    (a.out/'checks.json').write_text(json.dumps(dict(leaseCases=result.strip(),metadataEdges=87380,maxID=87380,farGroundInsideAndOutsideBothRadiiAtBothAltitudes=True,
      distinctCornerLeaves=25,independentCornerCoverage=True,sixtyFourRootsNeed=68,cornerAndNegativeOutput=negative),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('host','overlay','index','cxx','out','scale'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
