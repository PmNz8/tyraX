"""Replay each published cut, including every update behind the entry panel."""
from lab11 import *
import observe10 as observer
from metrics7 import loadz,savez,origin
from detail8 import ok
from quality7 import q,observe,pct
from concurrent.futures import ProcessPoolExecutor
oldmarks=observer.marks
def marks(name,m,rows):
    tag=name.split('_')[0].split('-')[0]
    points={'relocate':[0,240,244],'hover':[0],
            'pad':[0,24,120,168,213,306,340,342,395,457,460,470,493,540,662,746]}
    if tag not in points:return oldmarks(name,m,rows)
    return sorted(set(points[tag]+[r['i'] for r in rows if r['i']>=0 and r['screen']&4 and not r['screen']&1]))
observer.marks=marks
def assess(job):
    return observer.assess(*job)
def replay(arm,name,ref):
    # Re-observe the second publication using the recorded control rays.
    # Do not reuse the candidate's culling result at another viewpoint.
    m,_,rows=read(R/arm/name);_,_,before=read(R/ref/name)
    sim=q.host(SRC,HOST);slots={};out=[]
    for r,c in zip(rows,before):
        if r['done']!=NONE:slots[r['slot']]=q.triple(r['done'])
        sim.media.cache=set(slots.values())
        q.rebuild(sim,r,None)
        assert not r['pressure'],(arm,name,r['i'])
        pose={**r,**{k:c[k]for k in 'x z eye h yaw pitch vx vz'.split()}}
        o=observe(sim,pose,48,None,True)[0]
        out.append(dict(step=r['i'],hits=o['hits'],geometry=pct(o,'geometric'),phase=pct(o,'credit'),
            passed=ok(o,'geometric'),phaseOK=ok(o,'credit'),screen=r['screen']))
    path=R/'common'/arm/(name+'.json.gz')
    savez(path,out)
    print(arm,name,'control camera',sum(v['passed']for v in out),len(out),flush=True)
if __name__=='__main__':
    jobs=[]
    for group in sys.argv[1:]:
        arm,kind,*names=group.split(':')
        for name in names:
            if kind.startswith('vs-'):replay(arm,name,kind[3:])
            else:jobs.append((arm,name,kind))
    if jobs:
        with ProcessPoolExecutor(min(int(os.environ.get('H11_JOBS','4')),len(jobs)))as pool:
            list(pool.map(assess,jobs))
