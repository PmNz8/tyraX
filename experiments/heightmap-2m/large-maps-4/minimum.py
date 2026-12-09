"""Deliberately insufficient support on a real coincident vertex. This is a negative control."""
from campaign import *
from proof import incidence
def negative(src,work,out):
    base=poses('pressure',Atlas(src,work).src)[0]
    c=inputs('C1','start',cap=7168);sim=runtime(src,work,'C1','start',c)
    rows=[];snapshots={}
    for i in range(94):
        # Warm on the ordinary path, then require all 81 roots without culling.
        if i in (60,78):
            cap=2592 if i==60 else 7168
            c['ceiling']=cap
            sim.lib.setup(sim.spec.ctypes.data,sim.mode,1,2,cap,int(i==60))
        t=sim.update(i,base)
        if 60<=i<78:
            assert t['discarded']==2592 and t['triangles']==2592 and t['kept']==0<t['floorRank']
            assert t['supportWait']==t['unsafe']==1 and not t['collisionWait'] and t['gap']==0
            assert t['attempts']==2 and t['counts']<=7
            if i in (60,77):snapshots[i]=incidence(sim.output)
        if i>=78:assert sim.safe
        rows.append(t)
    sim.finish()
    dump(out/'minimum.json.gz',dict(code=code(),driver=sha(HOME/'minimum.py'),trace=cols(rows),pose=base,views=snapshots))
    print('18 honest refusals, immediate recovery')
if __name__=='__main__':negative(*map(Path,sys.argv[1:4]))
