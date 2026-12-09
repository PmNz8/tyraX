"""Host policy, bounded preparation and the C++ geometry interface."""
import math,heapq,ctypes as C
from collections import Counter
from time import perf_counter_ns as tick
import numpy as np
from common import CFG,STUDY,read
from channel import Paired
from simulation import native,align,DIR,Media,STEP,Simulation
from functools import lru_cache

def memory(c):
    # Dense two-bank expansion. CPU grids are never referenced by a reader after packing.
    u=c['units'];r=c['radius'];tri=c['tri'];n=(r*2//1024+1)**2
    commands=(tri+31)//32
    io=CFG['io'][c['io']]
    stg=align(16960+4094)
    parts=dict(residual=1710638,coarse=align(129*129*4),codeStack=98304,
        levels=4096,versions=align(u*384),gridIndex=align(1024*4+u*64),
        frontier=align((n+u*4+8)*24),history=align(u*48),request=align((2*u+8)*64),
        stage=max(1,io['slots'])*stg,records=2*align(3*tri*32),commands=2*align(commands*64),
        retire=align((u*2+8)*16),tileScratch=align(2048))
    if c['strategy'] in ('hull','belt'):parts['bounds']=align(2*81*4*u)
    fixed=sum(parts.values());slot=16960+64
    room=min(256,(c['ram']-fixed)//slot)
    slots=min(c['slots'] or room,room)
    return dict(parts=parts,fixed=fixed,slot=slot,pages=slots,full=fixed+slots*slot,valid=slots>=4,
        cap=u,roots=n,leaves=n+u*3,maxRecords=3*tri)

class Ladder:
    def __init__(self,c,dom):
        self.c=c;self.dom=dom
        levels=[int(math.log2(s)) for s in STUDY['ladder'][c['ladder']]][::-1]
        self.down=dict(zip(levels,levels[1:]))
        self.up={v:k for k,v in self.down.items()}
        self.f={a:1<<(a-b) for a,b in self.down.items()}
        self.price={a:(m*m-1)//3 for a,m in self.f.items()}
        self.count={a:(4*m+1)**2 for a,m in self.f.items()}
        self.last={}
        self.parents=lru_cache(maxsize=2048)(self._parents)
    def bank(self,k):
        e,x,z=k;g=16//self.f[e]
        return self.down[e]-1,x//g,z//g
    def _parents(self,k):
        e,i,j=k
        if e==8:return ()
        a=self.up[e];f=self.f[a]
        x,z=i//f,j//f;w=4<<a;u,v,n=self.dom
        p=[(a,x,z)]
        if i%f==0 and x*w>u:p.append((a,x-1,z))
        if i%f==f-1 and (x+1)*w<u+n:p.append((a,x+1,z))
        if j%f==0 and z*w>v:p.append((a,x,z-1))
        if j%f==f-1 and (z+1)*w<v+n:p.append((a,x,z+1))
        return tuple(p)
    def choose(self,x,z,h,yaw,t,which='now'):
        u,v,n=self.dom
        if which in self.last:
            i,j=self.last[which][0][:2]
            if i-.125<=x<i:x=i
            if j-.125<=z<j:z=j
        key=min(u+n-1,max(u,int(x))),min(v+n-1,max(v,int(z))),int(h),int((yaw+22.5)//45)%8
        if self.c.get('yawGuard') and which in self.last:
            prev=self.last[which][0][3]
            if abs((yaw-45*prev+180)%360-180)<=24.5:key=(*key[:3],prev)
        if which in self.last and self.last[which][0]==key:
            t['reused']+=1
            return self.last[which][1]
        x,z,h,d=key
        r=self.c['radius'];cap=self.c['units'];bias=self.c['bias'];vx,vz=DIR[d]
        if self.c['strategy'] in ('hull','belt'):
            margin=min(x-u,z-v,u+n-1-x,v+n-1-z)
            # At a corner almost the entire local hierarchy can face the camera.
            safe=(self.c['tri']-32*(2*(r//1024)+1)**2)//112
            cap=min(cap,safe+(max(0,margin-96)*max(0,cap-safe))//384)
        heap=[];ordered={};left=cap
        def push(k):
            e,i,j=k;s=4<<e
            dx=i*s+s//2-x;dz=j*s+s//2-z
            t['nodeTests']+=1
            if max(0,abs(dx)-s//2)**2+max(0,abs(dz)-s//2)**2>r*r:return
            dot=vx*dx+vz*dz;cross=abs(vx*dz-vz*dx)
            b=1 if dot>=cross else max(1,bias//2) if dot>0 else bias
            if self.c['strategy']=='belt':b=1 if abs(dot)>=cross else bias
            score=(((dx*dx+dz*dz)*b+h*h//4+1)<<12)//(s*s)
            heapq.heappush(heap,(score,k))
        def accept(k):
            nonlocal left
            if k in ordered:return True
            e,i,j=k;price=self.price[e]
            if left<price:return False
            for parent in self.parents(k):
                t['supportTests']+=1
                if not accept(parent):return False
            if left<price:return False
            ordered[k]=1;left-=price
            a=self.down[e];f=self.f[e]
            if a>1:
                for m in range(i*f,(i+1)*f):
                    for l in range(j*f,(j+1)*f):push((a,m,l))
            return True
        for i in range(max(u//1024,(x-r)//1024),min((u+n)//1024,(x+r)//1024+1)):
            for j in range(max(v//1024,(z-r)//1024),min((v+n)//1024,(z+r)//1024+1)):push((8,i,j))
        while heap and left:accept(heapq.heappop(heap)[1])
        result=list(ordered)
        self.last[which]=(key,result)
        return result
    def advance(self,state,want,ready,t):
        duration=self.c['steps'];work=self.c['work'];left=self.c['units']
        need=set(want);serial=self.c['serial']
        locked=set()
        if serial:
            for k in state:locked.update(self.parents(k))
        new={};wait={}
        # Descending levels resolve dependencies in the same update. A reverse fade cannot outlive a support.
        for k,q in sorted(state.items(),key=lambda pair:-pair[0][0]):
            rate=2 if self.c['strategy'] in ('hull','belt') and k[0]<=6 and duration==16 else 1
            if duration==32:rate=1 if k[0]==8 else 2 if k[0]==7 else 4
            f=min(q+rate,duration) if k in need or k in locked else max(0,q-rate)
            if f:
                deps=self.parents(k);t['dependencyTests']+=len(deps)
                for p in deps:f=min(f,new.get(p,0))
            if f:
                new[k]=f;left-=self.price[k[0]]
            else:t['retirements']+=1
        for k in want:
            if k in state:continue
            t['lookups']+=1
            if self.bank(k) not in ready:continue
            e=k[0];price=self.price[e];cost=self.count[e]
            if price>left:
                wait[k]='oldCut';continue
            if cost>work:
                wait[k]='work';continue
            deps=self.parents(k);t['dependencyTests']+=len(deps)
            readySupport=all(state.get(p)==duration for p in deps) if serial else all(p in new for p in deps)
            if not readySupport:
                wait[k]='support';continue
            work-=cost;left-=price
            new[k]=1;t['prepared']+=1
        t['active']=len(new);t['units']=self.c['units']-left
        t['newSamples']=self.c['work']-work
        t['published']=sum(q==duration and state.get(k)!=duration for k,q in new.items())
        t['pendingSurface']=len(need-new.keys())
        t['transition']=sum(f<duration for f in new.values())
        t['reversals']=sum(k in state and q<state[k] for k,q in new.items())
        assert left>=0 and work>=0
        return new,wait

fields='grids retained surfaces edgeOnly newGrid blendVertices sourceReads phaseReads changedY hashProbes patches storedTriangles triangles edgeTriangles cellTests rejected tri2 tri4 tri8 tri16 tri32 tri64 tri128 tri256 packets inherited coarse surfaceBytes changedPatches overflow joins2 joins4 phaseWrites'.split()
class Metrics(C.Structure):
    _fields_=[(s,C.c_int32) for s in fields]+[('motion',C.c_double),('areaError',C.c_double)]
class Cam(C.Structure):
    _fields_=[(k,C.c_double) for k in 'x z yaw pitch eye'.split()]+[(k,C.c_int32)for k in 'r u v n duration cap all reset'.split()]
class Builder:
    def __init__(self,work,c,mem):
        self.lib=C.CDLL(str(work/'engine.dll'))
        self.lib.geometry.argtypes=[C.c_void_p,C.c_void_p,C.c_int]+[C.c_void_p]*6
        self.lib.getGrid.argtypes=[C.c_int];self.lib.getGrid.restype=C.POINTER(C.c_float)
        self.nodes=np.empty((mem['cap'],5),'<i4')
        self.ptr=np.empty(mem['cap'],np.uintp)
        self.tiles=np.empty((mem['leaves'],54),'<f4')
        self.stream=np.empty((2,c['tri'],3,8),'<f4')
        self.times=np.zeros(2,'<i8')
        self.m=Metrics()
    def build(self,sim,frame,pose,t):
        c=sim.cfg
        mode={'cone':0,'whole':1,'hull':2,'belt':2}[c['strategy']]
        cam=Cam(*pose[:2],math.radians(pose[4]),math.radians(pose[5]),pose[2],c['radius'],*sim.domain,c['steps'],c['tri'],
            mode,int(frame==0))
        state=sim.state;p=sim.media;lad=sim.lad
        for idx,(k,q) in enumerate(state.items()):
            e,i,j=k;f=lad.f[e];self.nodes[idx]=(e,i,j,f,q)
            key=lad.bank(k)
            if k not in sim.address:
                p.mark(key)
                off=((j*4*f%64)*65+(i*4*f%64))*4
                sim.address[k]=p.cache[key][0].ctypes.data+off
            self.ptr[idx]=sim.address[k]
        m=self.m;stream=self.stream[frame%2]
        rc=self.lib.geometry(C.byref(cam),self.nodes.ctypes.data,len(state),self.ptr.ctypes.data,p.base.ctypes.data,
            self.tiles.ctypes.data,stream.ctypes.data,C.byref(m),self.times.ctypes.data)
        assert rc==C.sizeof(Metrics)
        t.update({k:getattr(m,k) for k in fields})
        t['motion']=m.motion;t['bakeNs']=int(self.times[0]);t['packNs']=int(self.times[1])
        t['records']=m.triangles*3;t['packBytes']=m.triangles*96
        t['boundBytes']=8*m.coarse;t['boundSamples']=m.coarse
        t['samples']=m.sourceReads+m.coarse+3*(sim.collision is not None)
        t['boundInputReads']=9*m.coarse
        t['versionsLive']=sum(self.nodes[i,3]**2*16+8*self.nodes[i,3]+1 for i in range(len(state))) if 4 in lad.f.values() else 81*len(state)
        t['reservedStreamUsed']=t['packBytes']+m.packets*64+getattr(self,'prior',0)
        self.prior=t['packBytes']+m.packets*64
        t['degenerates']=0
        assert m.newGrid==t['prepared'] and m.blendVertices<=81*c['units']
        sim.draw=self.tiles[:m.patches];sim.output=stream[:m.triangles]
        if m.overflow:raise OverflowError((frame,m.triangles,m.overflow))
class Cut:
    def __init__(self,src,work,c,dom,check=False):
        self.cfg=c;self.domain=dom;self.mem=memory(c);self.lad=Ladder(c,dom)
        assert self.mem['valid'],self.mem
        self.bank=self.lad.bank;self.state={};self.address={};self.capacity=self.mem['pages']
        self.media=(Paired if c['group'] else Media)(src,64,c['io'],self.mem)
        self.builder=Builder(work,c,self.mem);self.check=check
    def update(self,frame,pose):
        x,z,_,h,yaw,pitch,vx,vz,label=pose
        c=self.cfg;t=Counter();begin=tick();m=self.media
        self.wanted=want=self.lad.choose(x,z,h,yaw,t)
        keys=[native(x,z,64),*(self.bank(k) for k in want)]
        if c.get('foot'):
            # At speed, request only the next collision page, without building a speculative cut.
            if vx or vz:keys.insert(1,native(max(0,x+.4*vx),max(0,z+.4*vz),64))
            elif c['foot']!='track' or (frame and 0<max(abs(x-self.lastX),abs(z-self.lastZ))<=.125):
                keys[1:1]=[native(x+a,z+b,64) for a in (-.125,.125) for b in (-.125,.125)]
            self.lastX,self.lastZ=x,z
        if c['pre'] and (vx or vz):
            a=max(0,min(32768,x+vx*c['pre']));b=max(0,min(32768,z+vz*c['pre']))
            forecast=self.lad.choose(a,b,h,yaw,t,'forecast')
            keys.extend([native(a,b,64),*(self.bank(k)for k in forecast)])
        t['selectNs']=tick()-begin;start=tick()
        self.mem['pages']=min(self.capacity,6) if c['route']=='pressure' and frame<180 else self.capacity
        ready=m.service(frame,keys,{self.bank(k) for k in self.state},t,label=='jump')
        self.collision=m.collision(x,z)
        t['collisionWait']=int(self.collision is None);t['ioNs']=tick()-start;start=tick()
        new,self.wait=self.lad.advance(self.state,want,ready,t)
        released=self.state.keys()-new.keys()
        if released:m.retire.append((frame+3,{self.bank(k) for k in released}))
        for k in released:del self.address[k]
        self.state=new
        t['held']=sum(len(p) for _,p in m.retire)
        t['decisionNs']=tick()-start
        self.builder.build(self,frame,pose,t)
        t['hostNs']=tick()-begin
        t['usedBytes']=self.mem['fixed']+len(ready)*self.mem['slot']
        t['requestedSplits']=len(want);t['readySplits']=sum(self.bank(k) in ready for k in want)
        t['desiredPages']=len(m.wanted)
        t['residentPayload']=len(ready)*65*65*4
        t['pageEpoch']=m.epoch
        t['activePins']=len({self.bank(k) for k in self.state})
        assert all(m.cache[self.bank(k)][0].ctypes.data+4*((k[2]*4*self.lad.f[k[0]]%64)*65+
                   k[1]*4*self.lad.f[k[0]]%64)==self.address[k] for k in new)
        assert t['usedBytes']<=self.mem['full']<=c['ram']
        assert all(self.bank(k) in ready and all(new.get(a,0)>=q for a in self.lad.parents(k))for k,q in new.items())
        return t
    def finish(self):
        d=Simulation.finish(self)
        self.lad.parents.cache_clear()
        return d
