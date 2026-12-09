"""Observer only. Canonical first hits, continuity tests and independent source checks."""
import ctypes as C
from functools import lru_cache
import numpy as np
from layout import *
from routes import ground,bake
from pages import sha

def row(k,grids,base):
    l,i,j=k;s=2<<(l+1)
    if l==6:
        g=base[4*j:4*j+5,4*i:4*i+5]
        return (i*4*s,j*4*s,s,1),g,None
    k=(l+1,i//2,j//2);x=i%2*4;z=j%2*4
    a,m=grids[k]
    return (i*4*s,j*4*s,s,0),a[z:z+5,x:x+5],m[z:z+5,x:x+5]
def mesh(tiles,grids,base):
    out=np.ones((len(tiles),54),dtype='<f4')
    for b,k in zip(out,tiles):
        b[:4],g,m=row(k,grids,base)
        b[4:29]=g.ravel()
        if m is not None:b[29:]=m.ravel()
    return out

class Observer:
    def __init__(self,root):
        self.src=np.memmap(root/'gen/H2-32768.f32',dtype='<f4',mode='r',shape=(16385,16385))
        self.dll=C.CDLL(str(root/'oracle.dll'))
        self.dll.trace.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p]
        self.dll.trace.restype=C.c_int
    def trace(self,data,pose,n,ref=None):
        out=np.empty((n,n,6),'<f8');stats=np.zeros(3,'<f8')
        a=np.array(pose,'<f8')
        assert data.dtype==np.float32 and data.flags.c_contiguous
        rc=self.dll.trace(data.ctypes.data,0 if data.shape[1]==54 else len(data),len(data),a.ctypes.data,n,
            None if ref is None else ref.ctypes.data,out.ctypes.data,stats.ctypes.data)
        assert not rc and np.isfinite(out).all() and stats[0]<=CFG['numeric']['sharedEdgeMetres'],(rc,pose,stats)
        return out,stats
    @lru_cache(maxsize=256)
    def reference(self,pose,n):return self.trace(self.src,pose,n)[0]
    def compare(self,draw,camera,r,dom):
        x,z,y,h,yaw,pitch,*_=camera
        pose=(x,z,y,math.radians(yaw),math.radians(pitch),r,*dom)
        n=CFG['samplesAcross']
        ref=self.reference(pose,n)
        actual,check=self.trace(draw,pose,n,ref)
        hit=ref[:,:,0]>=0;drawn=actual[:,:,0]>=0
        both=hit&drawn;dist=ref[:,:,0]
        vert=abs(actual[:,:,2])
        step=actual[:,:,3]
        rule=CFG['visible']
        band=np.array(rule['maxStepByDistance'])
        target=band[np.searchsorted(band[:,0],dist),1]
        credited=both&(step>0)&(step<=target)&(vert<=np.maximum(rule['absoluteHeight'],rule['relativeHeight']*dist))
        def top(a):return np.where(a.any(0),a.argmax(0),n)
        sky=abs(top(hit)-top(drawn))
        depth=abs(actual[:,:,1]-ref[:,:,1])
        near=hit&(dist<=32)
        d=dict(hits=hit.sum(),credit=credited.sum(),near=near.sum(),native=(near&credited).sum(),
            missing=(hit&~drawn).sum(),extra=(drawn&~hit).sum(),edgeMax=check[0],edgePoints=check[1],
            below=max(0.,check[2]),skyAt=sky.argmax(),incomplete=(hit&(step<0)).sum(),
            tooCoarse=(hit&(abs(step)>target)).sum(),badY=(hit&(vert>np.maximum(rule['absoluteHeight'],rule['relativeHeight']*dist))).sum())
        for label,metric,mask in [('vertical',vert,hit),('depth',depth,both)]:
            k=(metric*mask).argmax()
            d.update({label+'Pixel':k,label+'X':actual.reshape(-1,6)[k,4]-16384,label+'Z':actual.reshape(-1,6)[k,5]-16384})
        return d,dict(vertical=vert[hit],depth=depth[both],sky=sky),dict(hit=hit,shown=drawn,credit=credited,vertical=vert,step=step,reference=dist)
    def check(self):
        def cast(a,x,z,y,pitch):
            return self.trace(a,(x,z,y,0,math.radians(pitch),512,0,0,(len(a)-1)*2),1)[0][0,0,0]
        plane=np.zeros((513,513),'<f4')
        assert abs(cast(plane,1.,1.,30.,45.)-30)<1e-10
        assert cast(plane,1,1,30,-15)==-1
        plane[1,1]=4
        # y=2-x, z=1.5. Second half of the first cell is y=2*(x-.5).
        assert abs(cast(plane,0.,1.5,2.,45.)-1)<1e-10
        h=HOME.parent/'inputs/HEIGHT.BIN'
        meta=json.loads(h.with_name('map.json').read_text())
        assert sha(h)==meta['sha256']
        a=np.fromfile(h,'<f4').reshape(513,513)
        assert np.isfinite(a).all()
        draw=np.ones((128*128,54),'<f4')
        for k,b in enumerate(draw):
            j,i=divmod(k,128)
            b[:3]=[8*i,8*j,2];b[4:29]=a[j*4:j*4+5,i*4:i*4+5].ravel()
        out=dict(sha=meta['sha256'],triangles=512*512*2,controlRays=0,common=0,edgeMax=0,vertical=0,depth=0,
                 plane=True,sky=True,diagonal=True)
        for i in range(8):
            pose=(511.25,513.75,ground(a,511.25,513.75)+12,i*math.pi/4,.25,512,0,0,1024)
            ref,_=self.trace(a,pose,48);test,c=self.trace(draw,pose,48,ref)
            hits=ref[:,:,0]>=0
            assert np.array_equal(hits,test[:,:,0]>=0)
            out['common']+=int(hits.sum());out['controlRays']+=hits.size
            for key,v in [('edgeMax',c[0]),('vertical',abs(test[:,:,2]).max()),('depth',abs(test[:,:,1]-ref[:,:,1]).max())]:
                out[key]=float(max(out[key],v))
        assert out['vertical']<1e-4 and out['depth']<1e-4
        return out
