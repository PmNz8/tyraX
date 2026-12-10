"""Count distinct, opaque instance colours surviving GS depth and player coverage."""
from lab10 import *
import statistics
def ids(arm,refarm,policy):
    name=f"speed40_{policy}_1_3_1";control=f"speed40-1_{policy}_1_3"
    p=W/'runs'/arm/name/'elf/H6.gs'
    m,_,rows=read(R/arm/name)
    ref,_,data=read(R/refarm/control)
    g=rows[m['prepare']:];h=data[ref['prepare']:]
    video=np.memmap(p,'u1','r').reshape(-1,448,448,4)
    assert len(video)==len(g)==len(h)
    results=[];hist=np.zeros(256,'i8')
    for r,s,frame in zip(g,h,video):
        assert r['i']==s['i'] and all(abs(r[k]-s[k])<=.0001 for k in 'x z eye pitch yaw px pz h submitted clip sample'.split())
        pixels=frame[:,:,1][(frame[:,:,0]==0)&(frame[:,:,2]==255)]
        hist+=np.bincount(pixels,minlength=256)
        # Retain exact unblended palette values only. A one-channel
        # rounding loss at an edge is not evidence for another instance.
        pure=pixels[(pixels>=8)&((pixels.astype('i2')-8)%7==0)]
        values,count=np.unique(pure,return_counts=True)
        assert all(8<=k<8+7*r['submitted'] for k in values.tolist()),(r['i'],r['submitted'],values)
        results.append(dict(i=r['i'],visible=len(values),large=int((count>=4).sum()),sent=r['submitted'],
           sameTerrain=bool(np.array_equal(r['active'],s['active'])and r['tri']==s['tri']),
           pixels={int((k-8)//7):int(n) for k,n in zip(values.tolist(),count)}))
    assert hist.sum()>0
    return dict(raw=sha(p),frames=len(g),
        mean={k:statistics.mean(r[k]for r in results)for k in ('visible','large','sent')},
        meanPixels=statistics.mean(sum(r['pixels'].values())for r in results),peak=max(r['visible']for r in results),peakFourPixels=max(r['large']for r in results),
        most=max(results,key=lambda r:r['visible']),empty=sum(not r['visible']for r in results),
        maxAnchorDelta=max(r['drift']for r in g),maxAnchorWarmup=max(r['drift']for r in rows[:m['prepare']]),
        equalCuts=sum(r['sameTerrain']for r in results),records=results)

if __name__=='__main__':
    data={}
    for arm,refarm,policy in [('ids','live',10),('idbase','fullbase',2),('idlive','fulllive',10)]:
        rec=ids(arm,refarm,policy)
        data[arm]=rec
        print(arm,rec['mean'],rec['peak'],rec['equalCuts'])
    paired=list(zip(data['idbase']['records'],data['idlive']['records']))
    assert all(a['sent']==b['sent']for a,b in paired)
    data['equivalence']=dict(frames=len(paired),identicalCoverage=sum(a['pixels']==b['pixels']for a,b in paired))
    save(R/'pixels.json',data)
