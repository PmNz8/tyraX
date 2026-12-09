"""Full-rate host path. The observation passes and their buffers are separate."""
import sys,math
from pathlib import Path
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parent/'large-maps-3'))
from scenario import *
from surface import Cut,native,Counter,tick
import zlib
EXTRAS='boundNs origin residual newWrites edgeWrites parentWrites planeTests discarded overflowExtra firstStored firstCells attempts counts countCells floorRank kept projected countTiles'.split()
def config(rt,model=0,math=0,foot=False,local=False,cadence=1,offset=0,io=None,r=4096,size=32768,cap=7168,delay=False,test=0):
    c=finalist('belt',rt,r=r,size=size,io=io or ('slow' if rt=='stress' else 'disc'))
    return dict(c,model=model,math=math,foot=foot,local=local,cadence=cadence,offset=offset,
                ceiling=cap,delay=delay,test=test)
def unpack(v):return (v>>24,(v>>12)&4095,v&4095)
class Candidate(Cut):
    def __init__(self,src,work,c):
        super().__init__(src,work/'c1',c,domain(c['world']))
        self.lib=lib=self.builder.lib
        self.logical={};self.ends={};self.release=[0,0];self.now=-1;self.checksum=[None,None]
        self.last=False;self.admitted=False;self.sign={};self.selected=set()
        charge=256+384+128
        # Reuse the grid metadata for the quadrant mask and the command headers for fences.
        if charge:
            mem=self.mem;mem['parts']['extra']=charge;mem['fixed']+=charge
            self.capacity=mem['pages']=min(self.capacity,(c['ram']-mem['fixed'])//mem['slot'])
            mem['full']=mem['fixed']+mem['slot']*self.capacity
        self.plan=np.empty((192,2),'i4');self.metrics=np.empty(4,'i4')
        self.ex=np.empty(22,'i8')
        lib.setup.argtypes=[C.c_void_p]+[C.c_int]*5
        lib.choose.argtypes=[C.c_void_p]*3
        lib.counters.argtypes=[C.c_void_p];lib.under.restype=C.c_double
        lib.ahead.argtypes=[C.c_double]*2;lib.ahead.restype=C.c_double
        self.mode=c['model'];self.throttled=None;self.climb=False;self.lastH=None;self.prevError=None
        spec=np.array([*self.domain,c['radius'],c['tri'],192,972,16,3,1],'i4')
        self.spec=spec
        lib.setup(spec.ctypes.data,c['model'],int(c['local']),c['math'],c['ceiling'],c['test'])
    def update(self,i,p,audit=True):
        c=self.cfg;m=self.media;t=Counter()
        x,z,eye,h,yaw,pitch,vx,vz,label=p
        begin=tick();b=i%2;self.now+=1
        if c['delay'] and self.checksum[b] is not None:
            n,crc=self.checksum[b]
            assert zlib.crc32(self.builder.stream[b,:n])==crc
        t['stall']=max(0,self.release[b]-self.now)
        self.now+=t['stall'];assert self.now>=self.release[b]
        self.mem['pages']=min(self.capacity,6) if c['route']=='pressure' and i<180 else self.capacity
        if self.mem['pages']<12:self.throttled=yaw,pitch
        elif self.throttled is not None:
            a,beta=self.throttled
            if vx or vz or abs(math.remainder(yaw-a,360))>2 or abs(pitch-beta)>2:self.throttled=None
        u,v,w=self.domain
        margin=min(x-u,z-v,u+w-x,v+w-z)
        if self.lastH is not None:
            if h-self.lastH>=1:self.climb=True
            elif h-self.lastH<=.25:self.climb=False
        self.lastH=h
        limited=self.throttled is not None or margin<384 or (self.climb and pitch<40)
        mode=0 if limited else c['model']
        if mode!=self.mode:
            self.lib.setup(self.spec.ctypes.data,mode,int(c['local']),c['math'],c['ceiling'],c['test'])
            self.mode=mode;t['modelSwitch']=1
        t['modelNow']=mode
        data=np.asarray(p[:6],'f8')
        self.lib.choose(data.ctypes.data,self.plan.ctypes.data,self.metrics.ctypes.data)
        count,t['nodeTests'],t['supportTests'],t['tilt']=self.metrics.tolist()
        if t['nodeTests']:self.wanted=[unpack(k) for k in self.plan[:count,0].tolist()]
        else:t['reused']=1
        want=self.wanted
        keys=[native(x,z,64),*(self.bank(k) for k in want)]
        if c['foot']:
            if vx or vz:keys.insert(1,native(max(0,x+.4*vx),max(0,z+.4*vz),64))
            elif c['foot'] is True or (i and 0<max(abs(x-self.lastX),abs(z-self.lastZ))<=.125) or (
                    (c['foot']=='guard' or (c['foot']=='bounded' and m.epoch==1 and label!='jump')
                     or (c['foot']=='fringe' and (x!=int(x) or z!=int(z)) and m.epoch==1))
                    and self.mem['pages']>=12 and (not i or getattr(self,'guard',False))):
                keys[1:1]=[native(max(0,x+a),max(0,z+b),64) for a in (-.125,.125) for b in (-.125,.125)]
            if not i:self.guard=self.mem['pages']>=12
            self.lastX,self.lastZ=x,z
        start=tick();t['selectNs']=start-begin
        ready=m.service(i,keys,{self.bank(k) for k in self.state},t,label=='jump')
        self.collision=m.collision(x,z)
        t['collisionWait']=int(self.collision is None);t['ioNs']=tick()-start;start=tick()
        old=self.logical;state=self.state
        new,self.wait=self.lad.advance(old,want,ready,t)
        fast=vx*vx+vz*vz>=400 and h<=16
        if c['boost'] and fast and not self.admitted:
            for k,q in new.items():
                if 1<q<16 and q>old.get(k,16):
                    step=(1 if k[0]<=6 else 0) if c.get('anchor') else (1 if k[0]>=7 else 2)
                    target=min(16,q+step)
                    for dep in self.lad.parents(k):target=min(target,new[dep])
                    new[k]=target;t['accelerated']+=int(target>q)
                    t['published']+=int(q<16==target)
                    t['transition']-=int(q<16==target)
        released=old.keys()-new.keys()
        if released:m.retire.append((i+3,{self.bank(k) for k in released}))
        for k in released:del self.address[k]
        self.logical=new
        scheduled=(i%c['cadence']==c['offset'])
        self.state=new if scheduled else {k:state.get(k,q) for k,q in new.items()}
        t['scheduled']=int(scheduled)
        t['decisionNs']=tick()-start
        self.builder.build(self,i,p,t)
        self.lib.counters(self.ex.ctypes.data)
        t.update(dict(zip(EXTRAS,self.ex.tolist())))
        self.under=self.lib.under()
        self.safe=self.collision is not None and abs(self.collision-self.under)<=.25 and eye-self.under>=.1
        if self.safe and t['discarded'] and t['kept']<t['floorRank']:
            self.safe=False;t['supportWait']=1
        if self.safe and fast and c['predict'] and not self.admitted:
            if c.get('anchor'):
                err=self.under-self.collision
                if (not new.get((5,min(int(x),u+w-1)//128,min(int(z),v+w-1)//128))
                    or self.prevError is None or abs(err+2*(err-self.prevError))>.25):
                    self.safe=False;t['anchorWait']=1
            for dt in (.1,.2):
                a=max(u,min(u+w,x+dt*vx));z1=max(v,min(v+w,z+dt*vz))
                y=m.collision(a,z1);t['probeCount']+=1
                if y is None or abs(self.lib.ahead(a,z1)-y)>.25:
                    self.safe=False;t['predictWait']=1;break
        self.prevError=None if self.collision is None else self.under-self.collision
        self.started=self.admitted
        self.admitted|=self.safe
        self.release[b]=self.now+(5 if c['delay'] and i%37==0 else 2)
        if c['delay']:self.checksum[b]=len(self.output),zlib.crc32(self.output)
        t['hostNs']=tick()-begin
        if not audit:return t
        t['bankLag']=self.now-i;t['lagMax']=max((abs(self.state[k]-q) for k,q in new.items()),default=0)
        t['phaseHeld']=sum(self.state[k]!=q for k,q in new.items())
        t['shownActive']=sum(q<16 for q in self.state.values())
        t['unsafe']=int(not self.safe);t['relapse']=int(self.started and not self.safe)
        t['gate']=int(self.safe and not self.started)
        t['gap']=abs(self.under-(eye-h));t['clear']=eye-self.under
        if self.collision is not None:
            t['collisionError']=abs(self.collision-(eye-h))
            assert t['collisionError']<=1e-4,(i,p,self.collision)
        t['usedBytes']=self.mem['fixed']+len(ready)*self.mem['slot']
        t['requestedSplits']=len(want);t['readySplits']=sum(self.bank(k) in ready for k in want)
        t['desiredPages']=len(m.wanted);t['activePins']=len({self.bank(k) for k in new})
        t['held']=sum(len(pages) for _,pages in m.retire)
        t['changedDecision']=len(self.selected.symmetric_difference(want))
        self.selected=set(want)
        t['addedOff']=0 if scheduled else t['prepared']
        t['retiredOff']=0 if scheduled else len(released)
        t['worked']=int(t['blendVertices']>0)
        t['exception']=t['worked']*(not scheduled)
        t['consecutive']=t['worked']*int(self.last);self.last=t['worked']
        t['oldWrites']=t['blendVertices']-t['newWrites']
        t['effectiveBytes']=t['packBytes']+96*t['discarded']
        if not scheduled:assert not t['phaseWrites']
        for k in released:
            self.sign.pop(k,None)
            if self.ends.pop(k,None) is not None:t['cancelEnd']+=1
        for k,q in new.items():
            if k not in old:
                assert self.state[k]==q==1
                t['first']+=1 # zero added delay
            elif q!=old[k]:
                sign=1 if q>old[k] else -1
                if self.sign.get(k,sign)!=sign:t['flip']+=1
                self.sign[k]=sign
            if q==16 and old.get(k)!=16:self.ends[k]=i
            if k in self.ends:
                if q!=16:t['cancelEnd']+=1;del self.ends[k]
                elif self.state[k]==16:
                    lag=i-self.ends.pop(k);t['end'+str(lag)]+=1
                    assert lag<c['cadence']
        t['endQueue']=len(self.ends)
        assert all(m.cache[self.bank(k)][0].ctypes.data+4*((k[2]*8%64)*65+k[1]*8%64)==self.address[k] for k in new)
        assert t['usedBytes']<=self.mem['full']<=c['ram'] and t['triangles']<=c['ceiling']
        assert all(self.bank(k) in ready and all(self.state.get(a,0)>=q for a in self.lad.parents(k))for k,q in self.state.items())
        return t
