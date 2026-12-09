"""Observer side only. Bake cameras once. The service never receives an elevation array."""
import math,json
import numpy as np
from pathlib import Path
from layout import STEP
DT=STEP/3000000
def ground(a,x,z):
    x*=.5;z*=.5
    i=min(a.shape[1]-2,int(x));j=min(a.shape[0]-2,int(z))
    p,q,r,s=map(float,a[j:j+2,i:i+2].ravel())
    u=x-i;v=z-j
    return p+(q-p)*u+(r-p)*v if u+v<=1 else s+(r-s)*(1-u)+(q-s)*(1-v)
def track(name):
    """Output relative XZ metres, AGL, yaw, downward pitch, velocity XZ and event."""
    def hold(n,x,z,h,y,p,label):
        for f in range(n):yield x,z,h,y,p,0.,0.,label if not f else ''
    def fly(n,x,z,h,y,p,s,label,end=None,finish=None):
        vx=s*math.cos(math.radians(y));vz=s*math.sin(math.radians(y))
        for f in range(n):
            t=f/n
            yield x+vx*f*DT,z+vz*f*DT,h+(end-h)*t if end!=None else h,y,p+(finish-p)*t if finish!=None else p,vx,vz,label if not f else ''
    if name=='turn':
        x,z=3056,-3072.125
        yield from fly(120,x,z,12,0,20,20,'cold')
        x+=120*DT*20
        yield from hold(60,x,z,12,180,20,'turn')
        yield from hold(60,x,z,12,0,20,'return')
        yield from fly(60,x,z,12,0,20,40,'restart')
        yield from hold(61,x+60*DT*40,z,12,0,20,'stop')
    elif name in ('lap','ridge'):
        x,z=(8704,-5632) if name=='ridge' else (3328,7680)
        q=math.sqrt(.5)*40*DT*120
        x-=q;z-=q
        for lap in range(1 if name=='ridge' else 3):
            yield from fly(240,x,z,12,45,19,40,'out')
            yield from hold(60,x+2*q,z+2*q,12,225,19,'reverse')
            yield from fly(240,x+2*q,z+2*q,12,225,19,40,'back')
            yield from hold(91,x,z,12,45,19,'home')
    elif name=='long':
        x,z=3072,-3072
        yield from hold(120,x,z,12,0,20,'warm')
        yield from fly(2880,x,z,12,0,20,40,'depart')
        yield from hold(60,x+2880*DT*40,z,12,180,20,'reverse')
        yield from fly(2880,x+2880*DT*40,z,12,180,20,40,'return')
        yield from hold(181,x,z,12,0,20,'home')
    elif name=='walk':
        x,z=-4500,5100
        yield from fly(300,x,z,1.8,90,8,1.6,'walk')
        yield from hold(121,x,z+300*DT*1.6,1.8,90,8,'stop')
    elif name=='jitter':
        for f in range(180):
            yield 3072+.025*(-1)**f,-3072+.025*(-1)**(f//2),8,0,17,0.,0.,'oscillate' if not f else ''
        yield from hold(241,3072,-3072,8,0,17,'settle')
    elif name=='high':
        x,z=-5200,11000
        for n,h,end,s,p,f,label in [(240,2,500,20,16,34,'rise'),(240,500,500,40,34,34,'cruise'),
                                     (240,500,2,20,34,16,'descend')]:
            yield from fly(n,x,z,h,0,p,s,label,end,f)
            x+=n*DT*s
        yield from hold(181,x,z,2,0,16,'land')
    elif name=='edge':
        for sign in (-1,1):
            t=sign*(16384-120*DT*20*math.sqrt(.5));angle=45 if sign==1 else 225
            yield from fly(120,t,t,10,angle,24,20,'edge' if sign==-1 else 'jump')
            yield from hold(101,sign*16384,sign*16384,10,(angle+180)%360,24,'corner')
    elif name=='pressure':
        yield from hold(180,3072,-3072,12,0,20,'restrict')
        yield from hold(361,3072,-3072,12,0,20,'restore')
    elif name=='stress':
        for x,z,n in [(3072,-3072,2),(-14080,13824,3),(3072,-3072,105),(16000,1250,360),(3072,-3072,481)]:
            yield from hold(n,x,z,12,180,20,'jump')
    elif name in ('scale','flat','exposure'):
        x,z={'scale':(512,1536),'flat':(512,512),'exposure':(-14080,13824)}[name]
        yield from hold(151,x,z,12,0,20,'east')
        yield from hold(151,x,z,12,180,20,'west')
    else:raise ValueError(name)
def bake(a,name):
    out=[]
    for x,z,h,y,p,vx,vz,label in track(name):
        x+=16384;z+=16384
        assert min(x,z)>=0 and max(x,z)<=32768
        out.append((x,z,ground(a,x,z)+h,h,y,p,vx,vz,label))
    return out
def domain(size):
    return {1024:(16384,17408,1024),4096:(15360,16384,4096),
            8192:(13312,14336,8192),32768:(0,0,32768)}[size]
def samples(cameras):
    events=[i for i,t in enumerate(cameras) if t[-1]]
    last=len(cameras)-1
    return {last,*range(0,last,15),*(min(last,f+dt) for f in events for dt in (0,3,7,8,15,30,45,60,90,120,180,240,300)),*(f-1 for f in events if f)}
