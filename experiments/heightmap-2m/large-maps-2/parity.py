"""Replay actual page availability, compare every native decision and selected FP32 surfaces."""
from common import *
from surface import Cut
from schedule import finalist,matrix
from collections import Counter

def code(k):return (k[0]<<24)|(k[1]<<12)|k[2]
class Native:
    def __init__(self,sim,work):
        c=sim.cfg
        assert c['ladder']=='full' and c['steps']==16 and c['yawGuard']
        self.spec=np.array([*sim.domain,c['radius'],c['tri'],c['units'],c['work'],16,c['bias'],c['strategy']=='belt'],'i4')
        self.picker=C.CDLL(str(work/'planner.dll'))
        f=self.picker.decide
        f.argtypes=[C.c_void_p]*3+[C.c_int]+[C.c_void_p]*3;f.restype=C.c_int64
        self.plan=np.empty((480,2),'i4');self.active=np.empty_like(self.plan)
        self.metrics=np.zeros(7,'i4')
    def compare(self,i,pose,sim,t):
        ready=np.array([(code(k),1) for k in sim.media.cache],'i4')
        p=np.array(pose[:6],'f8')
        ns=self.picker.decide(self.spec.ctypes.data if not i else None,p.ctypes.data,ready.ctypes.data,len(ready),
                             self.plan.ctypes.data,self.active.ctypes.data,self.metrics.ctypes.data)
        wanted,active,tests,support,deps,prepared,_=self.metrics
        assert (len(sim.wanted),len(sim.state),t['nodeTests'],t['supportTests'],t['dependencyTests'],t['prepared'])==tuple(self.metrics[:6]),(i,self.metrics,t)
        assert [code(k) for k in sim.wanted]==self.plan[:wanted,0].tolist(),('plan',i)
        assert [[code(k),q]for k,q in sim.state.items()]==self.active[:active].tolist(),('state',i)
        return ns

def interp(a,f):
    """Four-term barycentrics in binary64, accepting a stack of 5x5 parent patches."""
    z,x=np.indices((4*f+1,4*f+1))
    i=np.minimum(x//f,3);j=np.minimum(z//f,3)
    u=x/f-i;v=z/f-j
    return (np.maximum(1-u-v,0)*a[:,j,i]+np.minimum(u,1-v)*a[:,j,i+1]+
            np.minimum(v,1-u)*a[:,j+1,i]+np.maximum(0,u+v-1)*a[:,j+1,i+1])

def grid_check(sim):
    # Reconstruct from the actual delivered pages, without calling any of the C++ blend functions.
    st=sim.state;lad=sim.lad;dom=sim.domain;dur=sim.cfg['steps']
    grids={};indices={k:i for i,k in enumerate(st)}
    error=0.;tested=terminal=0
    for e in sorted(lad.f,reverse=True):
        f=lad.f[e];side=4*f+1;keys=[k for k in st if k[0]==e]
        if not keys:continue
        parent=[];source=[];actual=[]
        q=np.array([st[k] for k in keys])[:,None,None]
        weights=np.broadcast_to(q,(len(keys),side,side)).copy()
        for m,k in enumerate(keys):
            _,i,j=k
            if e==8:a=sim.media.base;x=i*4;z=j*4
            else:
                up=lad.up[e];r=lad.f[up];a=grids[(up,i//r,j//r)];x=i%r*4;z=j%r*4
            parent.append(a[z:z+5,x:x+5])
            x=i*4*f%64;z=j*4*f%64
            source.append(sim.media.cache[sim.bank(k)][0][z:z+side,x:x+side])
            actual.append(np.ctypeslib.as_array(sim.builder.lib.getGrid(indices[k]),shape=(side,side)))
            for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
                x=(i+di)*(4<<e);z=(j+dj)*(4<<e)
                if dom[0]<=x<dom[0]+dom[2] and dom[1]<=z<dom[1]+dom[2]:
                    w=min(st.get((e,i+di,j+dj),0),st[k])
                    if di:weights[m,:,-1 if di==1 else 0]=w
                    if dj:weights[m,-1 if dj==1 else 0,:]=w
        weights[:,::f,::f]=q
        src=np.array(source,dtype='f8')
        generated=interp(np.array(parent,dtype='f8'),f)+(src-interp(src[:,::f,::f],f))*weights/dur
        complete=weights==dur
        generated[complete]=src[complete]
        actual=np.array(actual)
        assert np.array_equal(actual[complete],src[complete])
        tested+=src.size;terminal+=int(complete.sum())
        error=max(error,float(abs(actual-generated).max()))
        grids.update(zip(keys,generated.astype('f4')))
    assert error<=.0001,error
    return tested,terminal,error

def replay(src,work,c,obs,stored):
    poses=cameras(c['route'],obs.src);sim=Cut(src,work,c,domain(c['world']))
    cpp=Native(sim,work)
    times=[];splits=states=vertices=terminal=checked=0;worst=0.
    probes={0,7,9,13,16,24,36,60,len(poses)-1,*range(0,len(poses),240)}
    for j,p in enumerate(poses):
        if p[-1]:probes.update((j,j+1,j+6,j+14,j+30))
    for i,pose in enumerate(poses):
        t=sim.update(i,pose)
        times.append(cpp.compare(i,pose,sim,t))
        splits+=len(sim.wanted);states+=len(sim.state)
        if stored:
            for field,value in zip(stored['columns'],stored['updates'][i]):
                if not field.endswith('Ns') and not field.startswith('wait_') and field!='collisionError':
                    assert value==t[field],(i,field,value,t[field])
        if i in probes:
            count,settled,delta=grid_check(sim)
            vertices+=count;terminal+=settled;worst=max(worst,delta);checked+=1
    sim.finish()
    print(name(c),len(times),vertices,worst,flush=True)
    return dict(frames=len(times),orderedIds=splits,states=states,views=checked,vertices=vertices,
                nativeVertices=terminal,maxError=worst,decisionNs=summary(times),plannerBytes=cpp.metrics[-1],
                surfaceBytes=sim.builder.lib.fixedObject(),replayMatched=bool(stored),timings=times)

if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4]);obs=Judge(src,work);reports={}
    for c in matrix('qualification'):
        key=name(c)
        if key in reports:continue
        raw=out/'raw'/(key+'.json.gz')
        reports[key]=replay(src,work,c,obs,read(raw) if raw.exists() else None)
        dump(out/'parity.json.gz',reports)
