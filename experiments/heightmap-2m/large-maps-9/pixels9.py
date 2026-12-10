"""Count distinct, opaque instance colours surviving GS depth and player coverage."""
from lab9 import *
def ids(name,control):
    p=W/'runs/ids'/name/'elf/H6.gs'
    m,_,rows=read(R/'ids'/name)
    ref,_,data=read(R/'live'/control)
    g=rows[m['prepare']:];h=data[ref['prepare']:]
    video=np.memmap(p,'u1','r').reshape(-1,448,448,4)
    assert len(video)==len(g)==len(h)
    results=[];hist=np.zeros(256,'i8')
    for r,s,frame in zip(g,h,video):
        assert all(r[k]==s[k]for k in 'x z eye pitch yaw px pz h submitted clip sample'.split())
        pixels=frame[:,:,1][(frame[:,:,0]==0)&(frame[:,:,2]==255)]
        hist+=np.bincount(pixels,minlength=256)
        # Retain exact unblended palette values only. A one-channel
        # rounding loss at an edge is not evidence for another instance.
        pure=pixels[(pixels>=16)&((pixels.astype('i2')-16)%12==0)]
        values,count=np.unique(pure,return_counts=True)
        assert all(16<=k<16+12*r['submitted'] for k in values.tolist()),(r['i'],r['submitted'],values)
        results.append(dict(i=r['i'],visible=len(values),large=int((count>=4).sum()),sent=r['submitted'],
           sameTerrain=bool(np.array_equal(r['active'],s['active'])and r['tri']==s['tri']),
           pixels={int((k-16)//12):int(n) for k,n in zip(values.tolist(),count)}))
    assert hist.sum()>0
    return dict(raw=sha(p),frames=len(g),peak=max(r['visible']for r in results),peakFourPixels=max(r['large']for r in results),
        most=max(results,key=lambda r:r['visible']),empty=sum(not r['visible']for r in results),
        maxAnchorDelta=max(r['drift']for r in g),maxAnchorWarmup=max(r['drift']for r in rows[:m['prepare']]),
        equalCuts=sum(r['sameTerrain']for r in results),records=results)
if __name__=='__main__':
    data={}
    for name in ['speed40','mix']:
        rec=ids(name+'_2_1_3_1',name+'_2_1_3_2')
        data[name]=rec;print(name,{k:x for k,x in rec.items()if k!='records'})
    save(R/'pixels.json',data)
