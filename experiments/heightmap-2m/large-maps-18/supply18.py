"""Optical coverage along the actual camera path. This tests suppliers, not visible pixels."""
from measure18 import *
from audit18 import key32
from functools import lru_cache

R=np.array([8,24,44,72,96,120,152,180,224,310,400,480,600,740,940,1150,1440,1660,1920,2250,2630,3020,3480,3900],dtype='f')
A=np.arange(-30,31,5,dtype='f')
NONE=0xffffffff

@lru_cache(maxsize=1)
def land():
    return np.memmap(MASTER,dtype='<f4',mode='r',shape=(16385,16385))[2::4,2::4].copy()

def coverage(arm,label):
    root=RESULTS/arm/label
    _,_,samples,_=load(root)
    config=doc(root.parent/'build.json')['settings18']
    near,mid,high,far=(config[n+'_R']for n in ('EDGE','MED','HIGH','FAR'))
    slots={};available=[];keep=[]
    for v in samples:
        if v['done']!=NONE:
            assert slots.get(v['slot'],NONE)==v['evicted']
            slots[v['slot']]=v['done']
        if v['screen']&1 or v['i']<0:continue
        assert len(slots)==v['resident']
        available.append(list(slots.values())+[NONE]*(51-len(slots)))
        keep.append(v['k'])
    rows=[]
    for step in range(0,len(keep),700):
        k=keep[step:step+700]
        slot=np.array(available[step:step+700],dtype='int64')
        def prop(key):return np.array([samples[i][key]for i in k],dtype='f')[:,None,None]
        az=np.radians(prop('yaw')+A[None,None,:])
        d=R[None,:,None]
        x=prop('x')+np.cos(az)*d
        z=prop('z')+np.sin(az)*d
        inside=(x>=0)&(x<32768)&(z>=0)&(z<32768)
        i=x.astype('i').clip(0,32767);j=z.astype('i').clip(0,32767)
        pos=np.arange(len(k),dtype='int64')[:,None,None]<<32
        inventory=((slot+pos[:,:,0]).reshape(-1))
        inventory.sort()
        def resident(l):
            key=(l<<24)|((i>>(7+l))<<12)|(j>>(7+l))
            q=(pos+key).reshape(-1)
            where=np.searchsorted(inventory,q)
            return (inventory[where.clip(max=len(inventory)-1)]==q).reshape(x.shape)
        def limit(l,b):
            side=2<<l
            return b*(.78+.001727*(key32(i//side,j//side,l)>>24))
        h=land()[j>>3,i>>3]
        eye=prop('eye')
        # A terrain or canopy point in the vertical cone. No occlusion model.
        delta=np.degrees(np.arctan2(eye-h-6.,d))-prop('pitch')
        view=inside&(np.abs(delta)<30.)
        hit=np.zeros(x.shape,bool)
        missing=np.ones(x.shape,bool)
        packed=[view]
        lo=0.
        for l,hi in ((2,limit(4,near)),(4,limit(5,mid)),(5,limit(6,high)),(6,far)):
            owns=(d>=lo)&(d<hi)
            ok=resident(l)
            hit|=ok&owns
            possible=(d>=lo*.95)&(d<hi*1.04)
            missing&=~(possible&ok)
            packed.extend([owns&view,owns&view&ok])
            lo=hi
        active=view&(d<far*.96)
        small=inside&(d*d+(eye-h)**2<32**2)
        packed.extend([active,active&~hit,active&missing,small,small&~resident(0)])
        data=np.stack([m.sum(2)for m in packed],axis=1).astype('u1')
        rows.append(data)
    if not rows:return
    q=np.concatenate(rows);total=q.sum(0)
    names='cone e2 ok2 e4 ok4 e5 ok5 e6 ok6 inner absent gaps fine missingFine'.split()
    out={name:list(map(int,v))for name,v in zip(names,total,strict=True)}
    def ratio(a,b):return float(a.sum()/max(1.,b.sum()))
    worst=np.max(q[:,11,:],axis=1)
    worstK=int(keep[np.argmax(worst)])
    result=dict(trace=sha(root/'H6.bin.gz'),test=label,arm=arm,frames=len(q),angles=A.tolist(),radii=R.tolist(),
          nominalMissing=ratio(total[10],total[9]),gapRate=ratio(total[11],total[9]),
          missingFine=ratio(total[13],total[12]),counts=out,worstK=worstK,worstRays=int(worst.max()),
          anyGap=int((worst>0).sum()))
    save(RESULTS/'supply18'/arm/(label+'.json'),result)
    print(label.split('_')[0],len(q),'missing/fine',round(result['gapRate']*100,3),round(result['missingFine']*100,3),
        'max',int(worst.max()),worstK,'absent by radius',' '.join(str(int(v))for v in total[11]),flush=True)
    return result

if __name__=='__main__':
    for s in sys.argv[1:]:
        arm,*tests=s.split(':')
        for label in tests:coverage(arm,label)
