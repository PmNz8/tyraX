"""Replay all timed publications through the independent, nonincremental D2 verifier."""
from base8 import *
from metrics7 import bank,deps
import ctypes as C,shutil,hashlib,time
def compile_plan(work):
    folder=work/'straight';folder.mkdir(exist_ok=True)
    sources={}
    for name in ['config.hpp','timers.hpp','numbers.hpp','picker.hpp','surface.hpp','visibility.hpp','straight.cpp']:
        f=next(src/name for src in [D,SEVEN,OLD] if (src/name).exists())
        sources[name]=base.sha(f);shutil.copyfile(f,folder/name)
    args=['g++','-std=c++17','-O3','-DH5_MODE=12','-DH7_VARIANT=16179','-DH8_OPT=15','-DH8_POLICY=4','-DH5_VALIDATE=0',
        '-ffp-contract=off','-static','-shared','straight.cpp','-o','plan.dll']
    subprocess.run(args,cwd=folder,check=True)
    save(R/'coverage/build.json',dict(inputs=sources,flags=args,compiler=base.sha(Path(shutil.which('g++'))),
        planner=base.sha(folder/'plan.dll'),oracle=base.sha(work/'resolve.dll'),reference=base.sha(OLD/'reconstruct.cpp')))
def reconstruct(work,rows):
    fn=C.CDLL(str(work/'straight/plan.dll')).straight
    ptr=C.c_void_p
    fn.argtypes=[ptr,ptr,C.c_int,ptr,ptr,ptr];fn.restype=None
    slots={};yaw=0;direct=0
    for r in rows:
        if r['done']!=NONE:slots[r['slot']]=r['done']
        assert r['yaw']in (0,180) and abs(r['vx'])in (0,120) and not r['vz']
        assert 512<r['x']<32256 and 512<r['z']<32256
        pose=np.array([r[k]for k in 'x z h yaw pitch vx'.split()],'<f8')
        counts=np.array([r['k']==0,r['model'],yaw!=r['yaw'],r['boost']],'<i4')
        yaw=r['yaw']
        pages=np.array(list(slots.values()),'<u4')
        plan=np.empty((192,2),'<u4');active=np.empty_like(plan)
        fn(pose.ctypes.data,pages.ctypes.data,len(pages),counts.ctypes.data,plan.ctypes.data,active.ctypes.data)
        assert tuple(counts[:3])==(r['count'],r['n'],r['new']),(r['i'],counts)
        if 'active'in r:
            assert np.array_equal(plan[:r['count']],r['plan']) and np.array_equal(active[:r['n']],r['active'])
            direct+=1
        else:r.update(plan=plan[:r['count']],active=active[:r['n']])
    return direct
def check(src,work,arm,case):
    dst=R/'coverage'/arm/(case+'.json')
    if dst.exists():return
    start=time.monotonic()
    m,t,rows=read(R/arm/case)
    assert rows and not m['detail']
    direct=reconstruct(work,rows) if m['route']==5 else len(rows)
    sim=quality.q.host(src,work)
    checked=clipped=survived=unmatched=vertices=tri=0;maxContact=0.
    slots={};digest=hashlib.sha256()
    for r in rows:
        if r['done']!=NONE:slots[r['slot']]=r['done']
        if m['route']==5:
            pages=set(slots.values());active=dict(r['active'].tolist())
            assert all(bank(k)in pages and 1<=v<=16 and all(v<=active.get(parent,0)for parent in deps(k))for k,v in active.items())
        data=quality.q.rebuild(sim,r,None)
        checked+=data['checked'];clipped+=data['clipped'];survived+=data['survivors']
        vertices+=data['vertices'];unmatched+=data['unmatched'];tri+=r['tri']
        maxContact=max(maxContact,data['contactError'])
        digest.update(r['active'].tobytes());digest.update(r['plan'].tobytes())
    assert survived==unmatched==0 and maxContact<=.0001
    save(dst,dict(frames=len(rows),controlled=m['frames'],explicit=direct,reconstructed=len(rows)-direct,
         triangles=tri,tests=checked,clipped=clipped,survivors=survived,vertices=vertices,unmatched=unmatched,
         maxContact=maxContact,cutDigest=digest.hexdigest(),hostSeconds=time.monotonic()-start))
    print(arm,case,len(rows),direct,round(time.monotonic()-start,2),flush=True)
if __name__=='__main__':
    src,work=map(Path,sys.argv[1:3])
    arm=sys.argv[3]
    if arm=='build':compile_plan(work)
    else:
        for name in sys.argv[4:]:check(src,work,arm,name)
