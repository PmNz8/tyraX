"""Independent float64 light checks. The production bake uses a C++ upper hull."""
from bake17 import *
import numpy as np
N=16385
def openmap(p,d='u1',c=1):
 return np.memmap(p,mode='r',dtype=d,shape=(N,N,c) if c>1 else (N,N))
h=openmap(MASTER,'<f4')
f=openmap(BAKE/'field.bin','u1',4)
b=openmap(BAKE/'blocker.u16','<u2')
al=openmap(BAKE/'albedo.bin','u1',4)
from paths17 import TRIPS

elev=CONFIG['elevation']
lo,hi=np.tan(np.deg2rad([elev-CONFIG['halfWidth'],elev+CONFIG['halfWidth']]))
sun=np.deg2rad(elev)
rgb=openmap(BAKE/'full.rgb','u1',3)
def palette(mode):
    p=BAKE/mode
    return openmap(p/'index.bin'),np.fromfile(p/'palette.bin','u1').reshape(256,4)[:,:3]

def describe(x):
    x=np.array(x,float)
    return dict(mean=float(np.mean(x)),p95=float(np.percentile(x,95)),p99=float(np.percentile(x,99)),peak=float(x.max()))

def horizon(u,v):
    # Exhaustive visibility from the master at one position. No hull, cache,
    # angular bins, distance cut-off or traversal of the baked blocker chain.
    if v==N-1:return -1.,0
    q=(h[v+1:,u].astype(float)-float(h[v,u]))/(2.*np.arange(1,N-v))
    k=int(q.argmax())
    return float(q[k]),k+1

def sky(u,v,dense):
    # Re-evaluate the exact quadrature on its 4 m lattice. A second,
    # finer integral uses independent angles, samples and radii to 1.8 km.
    if dense:
        r=np.unique(np.rint(np.geomspace(1,910,71))).astype(int)
        a=(np.arange(64)+.5)*(2*np.pi/64)
    else:
        r=np.array([1,2,3,5,8,12,18,27,40,60,90,135,202,303,455])
        a=np.arange(16)*np.pi/8
    dx=np.rint(np.outer(np.cos(a),r)).astype(int)
    dz=np.rint(np.outer(np.sin(a),r)).astype(int)
    x=u+dx;z=v+dz
    ok=(x>=0)&(z>=0)&(x<N)&(z<N)
    d=np.hypot(dx,dz)*2
    rise=(h[np.clip(z,0,N-1),np.clip(x,0,N-1)].astype(float)-float(h[v,u]))/d
    tang=np.maximum(0,np.where(ok,rise,0.).max(axis=1))
    return float(np.mean(1/(1+tang**2)))

def one(u,v):
    base=float(h[v,u])
    q,r=horizon(u,v)
    k=int(b[v,u])
    test=(float(h[v+k,u])-base)/(k*2) if k else -1.
    assert abs(q-test)<1.e-10
    s=np.clip((q-lo)/(hi-lo),0.,1.)
    visible=1-s*s*(3-2*s)
    a,c=max(0,u-1),min(u+1,N-1)
    j,l=max(0,v-1),min(v+1,N-1)
    dx=(float(h[v,c])-float(h[v,a]))/(2*(c-a))
    dz=(float(h[l,u])-float(h[j,u]))/(2*(l-j))
    dot=max(0.,(np.sin(sun)-dz*np.cos(sun))/np.sqrt(1+dx*dx+dz*dz))
    oc=np.mean([sky(x,z,False) for x in {u&~1,(u+1)&~1} for z in {v&~1,(v+1)&~1}])
    expected=np.array([visible,dot,oc])*255
    dif=np.abs(expected-f[v,u,:3])
    assert max(dif)<.501,(u,v,dif)
    more=sky(u,v,True)
    return dict(x=u*2,z=v*2,y=base,blockerDistance=k*2,blockerY=float(h[v+k,u]),
                heightAboveRay=float(h[v+k,u])-base-k*2*np.tan(sun),
                horizonDegrees=float(np.rad2deg(np.arctan(q))),visible=float(visible),
                cosine=float(dot),sky=oc,denseSky=more,error=dif.tolist(),material=int(al[v,u,3]),
                original=al[v,u,:3].tolist(),lit=rgb[v,u].tolist())

def sample(n=4096):
    rng=np.random.default_rng(20261212)
    cases=[one(int(x)*2,int(z)*2) for x,z in rng.integers(0,(N+1)//2,size=(n,2))]
    cases+=[one(x,z) for x in (0,2,N-3,N-1) for z in (0,2,N-3,N-1)]
    sites={}
    for q in TRIPS:
        x,z=q['target']
        assert x%2==z%2==0
        sites[q['name']]=one(x//2,z//2)
    allcases=cases+list(sites.values())
    ao=[abs(r['sky']-r['denseSky']) for r in allcases]
    result=dict(count=len(allcases),maxLSB=np.max([r['error'] for r in allcases],axis=0).tolist(),
                skyVsDense=describe(ao),sites=sites)
    assert result['skyVsDense']['p95']<.04
    print('Independent sky',result['skyVsDense'])
    return result

def globalproof():
    # Project each height onto the plane normal to the central sun ray.
    # A higher projected sample anywhere to the south blocks that ray.
    # Evaluate from the opposite end with a suffix maximum. Classify
    # only fully lit or dark texels as binary to keep the soft edge honest.
    counts=np.zeros(6,np.int64);kinds=np.zeros(4,np.int64)
    countsLight=np.zeros(256,np.int64)
    countsAO=countsLight.copy()
    maxCast=0
    for i in range(0,N,192):
        u=slice(i,i+192)
        y=h[:,u].astype(float)-np.arange(N)[:,None]*(2*np.tan(sun))
        blocked=np.maximum.accumulate(y[::-1],axis=0)[-1:0:-1]>y[:-1]
        vis=f[:-1,u,0]
        masks=[vis==0,vis==255,(vis>0)&(vis<255)]
        counts+=np.bincount((blocked+2*np.where(masks[0],0,np.where(masks[1],1,2))).ravel(),minlength=6)
        assert np.all(f[-1,u,0]==255)
        kinds+=np.bincount(al[:,u,3].ravel(),minlength=4)
        countsLight+=np.bincount(f[:,u,0].ravel(),minlength=256)
        countsAO+=np.bincount(f[:,u,2].ravel(),minlength=256)
        maxCast=max(maxCast,2*int(np.max(b[:-1,u],where=vis==0,initial=0)))
    counts[2]+=N
    assert counts[0]==counts[3]==0 and counts.sum()==N*N and kinds.sum()==N*N
    print('World',counts.tolist(),kinds.tolist(),maxCast)
    return dict(vertices=N*N,clearWithNoSun=int(counts[0]),shadow=int(counts[1]),lit=int(counts[2]),
                blockedWithFullSun=int(counts[3]),soft=int(counts[4]+counts[5]),maxFullShadowMetres=maxCast,
                kinds=kinds.tolist(),visibleHistogram=countsLight.tolist(),skyHistogram=countsAO.tolist())

def distortion(mode):
    codes,pal=palette(mode)
    src=openmap(BAKE/(mode+'.rgb'),'u1',3)
    hist=np.zeros(3*256**2,dtype=np.int64)
    lo=np.full(3,255);hi=np.zeros(3,int)
    for i in range(0,N,96):
        band=slice(i,i+96)
        decoded=pal[codes[band]].astype(np.int32)
        d=decoded-src[band]
        hist+=np.bincount(np.sum(d*d,axis=2).ravel(),minlength=len(hist))
        lo=np.minimum(lo,decoded.min(axis=(0,1)));hi=np.maximum(hi,decoded.max(axis=(0,1)))
    assert hist.sum()==N*N
    sq=float(np.dot(hist,np.arange(len(hist))))/(3*N*N)
    levels=[.5,.95,.99,1.]
    return dict(samples=N*N,channelRMSE=float(np.sqrt(sq)),psnr=10*np.log10(255**2/sq),
        rgbError=np.sqrt(np.searchsorted(hist.cumsum(),np.array(levels)*N*N)).tolist(),
        rgbMin=lo.tolist(),rgbMax=hi.tolist())

if __name__=='__main__':
    h=h.copy(); f=f.copy(); b=b.copy(); al=al.copy(); rgb=rgb.copy()
    tests=sample()
    save(BAKE/'light-sample.json',tests)
    stats=globalproof()
    stats.update(sample=tests,quantization=distortion('full'),input=sha(MASTER))
    print(stats['quantization'])
    save(BAKE/'light-proof.json',stats)
