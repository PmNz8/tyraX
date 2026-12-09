"""Host implementation of the cut, cache and displayed versions. No oracle import."""
from drive import *
from time import perf_counter_ns as tick
def signature(k,state,dom):
    l,i,j=k
    f=state[k]
    return (f,*(min(f,state.get(a,0)) if within(a,dom) else f for a in
        ((l,i-1,j),(l,i+1,j),(l,i,j-1),(l,i,j+1))))
def prepare(a):
    parent=a.copy()
    parent[0::2,1::2]=(a[::2,:-2:2]+a[::2,2::2])*.5
    parent[1::2,0::2]=(a[:-2:2,::2]+a[2::2,::2])*.5
    parent[1::2,1::2]=(a[:-2:2,2::2]+a[2::2,:-2:2])*.5
    return a,parent
def blend(pair,sig):
    a,parent=pair
    f,w,e,n,s=sig
    phase=np.full((9,9),f,dtype='f4')
    phase[1::2,0]=w;phase[1::2,-1]=e
    phase[0,1::2]=n;phase[-1,1::2]=s
    actual=np.where(phase==8,a,parent+(a-parent)*(phase*.125))
    return actual,phase==8

def native(x,z,p):
    return 0,min(16383,int(x/2))//p,min(16383,int(z/2))//p
class Simulation:
    def __init__(self,root,cfg,domain,core=None):
        self.cfg=cfg;self.domain=domain;self.cxx=core
        self.p=p=cfg['p'];self.radius=cfg['radius']
        self.mem=budget(self.radius,cfg['tri'],cfg['ram'],p,CFG['io'][cfg['io']]['slots'])
        assert self.mem['valid']
        self.capacity=self.mem['pages']
        self.media=Media(root,p,cfg['io'],self.mem)
        self.state={};self.grids={};self.raw={};self.sig={};self.old={}
        self.last={};self.retiring=[]
    def select(self,name,x,z,h,y,stats):
        r=self.radius;dom=self.domain
        i,j,n=dom
        if self.cfg.get('guard') and name in self.last:
            a,b=self.last[name][0][:2]
            if a-.125<=x<a:x=a
            if b-.125<=z<b:z=b
        key=(min(i+n-1,max(i,int(x))),min(j+n-1,max(j,int(z))),int(h),int((y+22.5)//45)%8)
        if name in self.last and self.last[name][0]==key:
            stats['reused']+=1
            return self.last[name][1]
        cut,tests,edges=plan(*key,r,dom,self.mem['cap'],self.cfg['strategy']=='square',self.cfg['strategy']=='axis')
        self.last[name]=(key,cut)
        stats['nodeTests']+=tests;stats['supportTests']+=edges
        return cut
    def update(self,frame,pose):
        x,z,y,h,yaw,pitch,vx,vz,label=pose
        stats=Counter()
        start=tick()
        p=self.p;dom=self.domain;r=self.radius
        self.roots=root_box(int(x),int(z),r,dom)
        self.wanted=want=self.select('now',x,z,h,yaw,stats)
        keys=[native(x,z,p),*(page(k,p) for k in want)]
        if self.cfg['strategy']=='ahead' and (vx or vz):
            u,v,n=dom
            a=min(u+n,max(u,x+vx));b=min(v+n,max(v,z+vz))
            future=self.select('next',a,b,h,yaw,stats)
            keys.extend([native(a,b,p),*(page(k,p) for k in future)])
        stats['selectNs']=tick()-start;io=tick()
        m=self.media
        if self.cfg['route']=='pressure':self.mem['pages']=min(6,self.capacity) if frame<180 else self.capacity
        pins={page(k,p) for k in self.state}
        ready=m.service(frame,keys,pins,stats,label=='jump')
        self.collision=m.collision(x,z)
        stats['collisionWait']=int(self.collision is None)
        stats['ioNs']=tick()-io;begin=tick()
        new=advance(self.state,want,ready,dom,p,self.mem['cap'],stats)
        removed=self.state.keys()-new.keys()
        if removed:
            m.retire.append((frame+3,{page(k,p) for k in removed}))
        self.retiring=[item for item in self.retiring if item[0]>frame]
        if removed:self.retiring.append((frame+2,len(removed)))
        stats['held']=sum(n for _,n in self.retiring)
        stats['decisionsNs']=tick()-begin;prep=tick()
        for k in removed:
            del self.sig[k],self.raw[k],self.grids[k]
        changed=set()
        for k,f in new.items():
            s=signature(k,new,dom)
            if self.sig.get(k)==s:continue
            if k not in self.raw:
                self.raw[k]=prepare(m.tile(k))
            self.sig[k]=s
            self.grids[k]=blend(self.raw[k],s)
            changed.add(k)
        stats['surfaces']=len(changed)
        stats['samples']=stats['prepared']*81+3*(self.collision is not None)
        stats['blendVertices']=len(changed)*81
        stats['surfaceBytes']=4*(stats['prepared']*162+stats['blendVertices'])
        stats['prepareNs']=tick()-prep;emit=tick()
        self.state=new
        self.tiles=geometry(new,self.roots,dom,stats)
        self.old,previous={},self.old
        for k in self.tiles:
            l,i,j=k
            parent=(l+1,i//2,j//2)
            mask=0
            if l>=0:
                mask=sum((key in new)<<q for q,key in enumerate(((l,i-1,j),(l,i+1,j),(l,i,j-1),(l,i,j+1))))
            self.old[k]=mask
            if previous.get(k)!=mask or parent in changed:stats['changedPatches']+=1
        stats['packBytes']=stats['records']*32
        stats['emitNs']=tick()-emit
        stats['hostNs']=tick()-start
        stats['usedBytes']=self.mem['fixed']+len(ready)*self.mem['slot']
        stats['residentPayload']=len(ready)*(p+1)**2*4
        stats['requestedSplits']=len(want)
        stats['readySplits']=sum(page(k,p) in ready for k in want)
        stats['desiredPages']=len(m.wanted)
        stats['signatureTests']=len(new)
        assert stats['triangles']<=self.cfg['tri'] and stats['records']<=self.mem['maxRecords']
        assert stats['usedBytes']<=self.cfg['ram'] and len(ready)<=self.mem['pages']
        assert all(page(k,p) in ready and all(new.get(a)==8 for a in support(k,dom)) for k in new)
        if self.cxx:self.cxx.check(self,pose,stats)
        return stats
    def finish(self):
        m=self.media
        d=dict(bootBytes=m.startBytes,bootTicks=m.startTicks,unused=sum(v[2] for v in m.cache.values() if not v[1]),
            outstanding=sum(v[3] for v in m.jobs.values()),resident=len(m.cache),used=len(m.seen))
        m.f.close()
        return d
