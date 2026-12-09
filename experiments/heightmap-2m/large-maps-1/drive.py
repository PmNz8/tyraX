"""Deterministic shared media channel. Only completed records expose FP32 payloads."""
from layout import *
from collections import OrderedDict
import numpy as np
class Media:
    def __init__(self,root,p,profile,mem):
        self.p=p;self.cfg=CFG['io'][profile];self.ideal=profile=='ideal'
        self.mem=mem;self.cache=OrderedDict();self.wanted={};self.jobs={}
        self.queue={};self.seen=set() # analysis-only reload history
        self.epoch=1;self.token=0
        self.f=open(root/f'pages{p}.bin','rb')
        self.meta=json.loads((root/'pages.json').read_text())[str(p)]['levels']
        self.base=np.fromfile(root/'base.f32',dtype='<f4').reshape(129,129)
        self.cursor=0;self.head=0
        self.startBytes=align(self.base.nbytes,2048)
        self.startTicks=0 if self.ideal else self.latency(self.startBytes,False)+3000*self.cfg['finishMs']
        self.pins=set();self.retire=[]
    def latency(self,size,seek):
        c=self.cfg
        return 3000*(c['startMs']+c['seekMs']*int(seek))+math.ceil(3000000*size/c['bytesPerSecond'])
    def where(self,k):
        l,i,j=k;m=self.meta[l]
        assert 0<=i<m['dim'] and 0<=j<m['dim']
        return m['offset']+(j*m['dim']+i)*m['stride']
    def fetch(self,k):
        l,i,j=k
        self.f.seek(self.where(k))
        buf=self.f.read(stride(self.p))
        header=np.frombuffer(buf,dtype='<u4',count=4)
        assert tuple(header[2:])==((l<<24)+(j<<12)+i,1)
        a=np.frombuffer(buf,dtype='<f4',count=(self.p+1)**2,offset=16).reshape((self.p+1,)*2)
        assert not a.flags.writeable
        return a
    def mark(self,k):
        # Last touch and first useful use are tracked separately.
        self.cache[k][1]=True
        self.cache.move_to_end(k)
    def install(self,k,req,now,stats):
        if k not in self.wanted or req[1]!=self.epoch or self.wanted[k][1]!=req[2]:
            stats['lateDrops']+=1;stats['waste']+=req[3];return
        if len(self.cache)>=self.mem['pages']:
            for old in self.cache:
                stats['victimTests']+=1
                if old not in self.pins and old not in self.wanted:break
            else:
                index=self.wanted[k][0]
                candidates=[(self.wanted[key][0],key) for key in self.cache if key not in self.pins]
                stats['victimTests']+=len(self.cache)
                if not candidates or max(candidates)[0]<=index:
                    stats['refused']+=1;stats['waste']+=req[3];return
                old=max(candidates)[1]
            removed=self.cache.pop(old)
            if not removed[1]:stats['waste']+=removed[2]
            stats['evicted']+=1
        self.cache[k]=[self.fetch(k),False,req[3]]
        stats['payloadInstalled']+=stride(self.p)
        stats['completed']+=1
        stats['reloaded']+=int(k in self.seen)
        self.seen.add(k)
        stats['waitTicks']+=now-req[4]
        stats['maxWaitTicks']=max(stats['maxWaitTicks'],now-req[4])
    def service(self,frame,keys,pins,stats,reset=False):
        now=frame*STEP
        self.retire=[item for item in self.retire if item[0]>frame]
        self.pins=pins.union(*(x[1] for x in self.retire))
        assert self.pins<=self.cache.keys()
        if reset:
            self.epoch+=1
            self.wanted.clear()
        needed={}
        for k in keys:
            if k in needed:continue
            if k in self.wanted:
                _,seq,at=self.wanted[k]
            else:
                self.token+=1;seq=self.token;at=now;stats['requests']+=1
            needed[k]=(len(needed),seq,at)
        stats['cancelled']=sum(k not in needed or needed[k][1]!=q[1] for k,q in self.queue.items())
        stats['reprioritized']=sum(k in self.queue and q[0]!=self.queue[k][0] for k,q in needed.items())
        self.wanted=needed
        for k,job in list(self.jobs.items()):
            if job[0]<=now:
                del self.jobs[k];self.install(k,job,now,stats)
        self.queue={k:v for k,v in needed.items() if k not in self.cache and k not in self.jobs}
        stats['lookups']+=len(needed)*2
        stats['pageChecks']+=len(keys)
        for k,(priority,seq,at) in list(self.queue.items()):
            if not self.ideal and len(self.jobs)>=self.cfg['slots']:break
            # Back-pressure prevents replacing a higher-priority resident with speculative work.
            if len(self.cache)+len(self.jobs)>=self.mem['pages']:
                stats['victimTests']+=len(self.cache)
                if not any(o not in self.pins and (o not in needed or needed[o][0]>priority) for o in self.cache):break
            off=self.where(k)
            first=off//2048;last=(off+stride(self.p)+2047)//2048
            size=(last-first)*2048;distance=abs(first-self.head)
            seek=distance>CFG['nearbySectors']
            stats['reads']+=1;stats['bytes']+=size;stats['scatter']+=distance;stats['seeks']+=int(seek)
            stats['padding']+=size-stride(self.p)
            self.head=last
            if not self.ideal:self.cursor=max(self.cursor,now)+self.latency(size,seek)
            job=(self.cursor+3000*self.cfg['finishMs'],self.epoch,seq,size,at)
            if self.ideal:self.install(k,job,now,stats)
            else:self.jobs[k]=job
            del self.queue[k]
        stats.update(queued=len(self.queue),inFlight=len(self.jobs),resident=len(self.cache),pins=len(self.pins),
           oldestTicks=max((now-v[2] for k,v in needed.items() if k not in self.cache),default=0))
        assert len(self.cache)<=self.mem['pages']
        return self.cache
    def collision(self,x,z):
        x=min(16384.,max(0.,x*.5));z=min(16384.,max(0.,z*.5))
        ix=min(16383,int(x));iz=min(16383,int(z))
        key=(0,ix//self.p,iz//self.p)
        if key not in self.cache:return None
        self.mark(key)
        a=self.cache[key][0]
        u=x-ix;v=z-iz;i=ix%self.p;j=iz%self.p
        return ((1-u-v)*float(a[j,i])+u*float(a[j,i+1])+v*float(a[j+1,i]) if u+v<=1 else
            (u+v-1)*float(a[j+1,i+1])+(1-u)*float(a[j+1,i])+(1-v)*float(a[j,i+1]))
    def tile(self,k):
        l,i,j=k;key=page(k,self.p)
        self.mark(key)
        a=self.cache[key][0];x=i*8%self.p;z=j*8%self.p
        return a[z:z+9,x:x+9].copy()
