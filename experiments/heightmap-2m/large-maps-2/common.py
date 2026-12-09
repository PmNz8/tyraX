"""Experiment routes and offline observer. Geometry and scheduling do not import the observer."""
import sys,math,json,time,ctypes as C
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'large-maps-1'
sys.path.insert(0,str(OLD))
from bench import read,dump,summary,CFG,STEP
from observe import Observer,mesh
from routes import samples,bake,ground,track,domain
STUDY=read(HERE/'study.json')
FULL,MIDDLE,HIGH=STUDY['limits']
def cameras(name,src):
    path=OLD/'results/cameras'/(name+'.json.gz')
    if path.exists():return read(path)
    out=[]
    def add(x,z,h,y,p,vx=0,vz=0,event=''):
        out.append([x,z,ground(src,x,z)+h,h,y,p,vx,vz,event])
    if name=='start':
        x,z,_,h,y,p,*_=read(OLD/'results/cameras/high.json.gz')[0]
        for i in range(151):add(x,z,h,y,p,event='spawn' if not i else '')
    if name=='orient':
        for k,(yaw,pitch) in enumerate([(0,2),(22.49,2),(22.51,2),(45,38),(91,48),(179,0),(270,25),(0,2)]):
            for i in range(76):
                a=yaw+(.025*(-1)**i if k==1 else 0)
                add(15012,24982,24,a,pitch,event='sector'+str(k) if not i else '')
    if name=='valley':
        a=math.radians(137);u=math.cos(a)*40;v=math.sin(a)*40
        for i in range(601):
            t=min(i,540)*STEP/3e6
            add(6831+u*t,26815+v*t,14,137 if i<540 else 317,15,u if i<540 else 0,v if i<540 else 0,
                {0:'fresh',540:'valleyReturn'}.get(i,''))
    if name=='exchange':
        for i in range(8401):
            t=min(i,8400-i)*STEP/3e6
            add(22528,8192+40*t,12,90 if i<4200 else 270,19,0,40 if i<4200 else -40,
                {0:'out',4200:'reverse'}.get(i,''))
    if name=='descent':
        # A separate 12 m/s descent with time for the cut to follow the eye.
        for i in range(3001):
            dt=max(0,min(i-360,2500))*STEP/3e6
            h=max(2,500-12*dt)
            pitch=0 if i<120 else 90 if i<240 else 65 if i<360 else max(17,65-1.2*dt)
            add(11184+20*dt,27384,h,0,pitch,20 if 360<=i<2860 else 0,0,
                {0:'horizon',120:'nadir',240:'oblique',360:'descend',2860:'land'}.get(i,''))
    assert out,name
    return out
def case(mode='view',route='turn',b=0,r=4096,io='disc',size=32768,ladder='full',units=100,
         steps=8,work=972,serial=False,bias=3,pre=0,group=False,slots=0,geom=None):
    old=mode in ('view','axis')
    return dict(strategy=mode,route=route,radius=r,world=size,io=io,p=64,guard=True,
        ram=STUDY['limits'][b][1],tri=STUDY['limits'][b if geom==None else geom][0],
        ladder='full' if old else ladder,units=0 if old else units,steps=8 if old else steps,
        work=324 if old else work,serial=True if old else serial,bias=0 if old else bias,pre=pre,group=group,slots=slots)
def name(c):
    s='{route}-{strategy}-{io}-r{radius}-w{world}-t{tri}-b{ram}'.format(**c)
    if c['strategy'] not in ('view','axis'):
        s+='-{ladder}-u{units}-m{steps}-q{work}-d{bias}'.format(**c)
        if c['serial']:s+='-serial'
        if c['pre']:s+='-pre'+str(c['pre'])
        if c['group']:s+='-group'
        if c['slots']:s+='-slots'+str(c['slots'])
        if c.get('yawGuard'):s+='-yaw'
        if c.get('foot'):s+='-track' if c['foot']=='track' else '-foot'
    return s
class Judge(Observer):
    def __init__(self,src,work):
        self.src=np.memmap(src/'gen/H2-32768.f32',dtype='<f4',mode='r',shape=(16385,16385))
        self.dll=C.CDLL(str(work/'oracle.dll'))
        self.dll.trace.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p]
        self.dll.trace.restype=C.c_int
    def trace(self,data,pose,n,ref=None):
        out,check=super().trace(data,pose,n,ref)
        if ref is not None:self.last=out,check
        return out,check
    def assess(self,draw,cam,r,dom,cache,n=48):
        before=CFG['samplesAcross'];CFG['samplesAcross']=n
        try:q,v,img=self.compare(draw,cam,r,dom)
        finally:CFG['samplesAcross']=before
        out,check=self.last
        hit=img['hit'];dist=img['reference'];old=img['credit'];s=img['step']
        bins=np.array(CFG['visible']['maxStepByDistance'])
        limit=bins[np.searchsorted(bins[:,0],dist),1]
        xs=out[:,:,4];zs=out[:,:,5]
        available=np.zeros_like(hit)
        # Native or finer supplied heights at the same physical position. No source lookups by simulation.
        for l in range(7):
            size=128<<l
            ids=np.array([i*4096+j for a,i,j in cache if a==l],dtype='i4')
            if not len(ids):continue
            u=np.clip(xs.astype('i4')//size,0,32768//size-1)
            w=np.clip(zs.astype('i4')//size,0,32768//size-1)
            available|=(limit>=2<<l)&np.isin(u*4096+w,ids,kind='sort')
        available|=limit>=256
        # Reject counterfeit ready flags by checking the entire declared native grid.
        gx=draw[:,0:1].astype('i4')//2;gz=draw[:,1:2].astype('i4')//2;d=draw[:,2:3].astype('i4')//2
        k=np.arange(25)
        diff=abs(self.src[gz+(k//5)*d,gx+(k%5)*d]-draw[:,4:29])
        if ((diff>1e-4)&(draw[:,29:]!=0)).any():raise ValueError('false native target')
        suitable=hit&(abs(s)<=limit)
        settled=suitable&(s>0)
        usable=settled&available&img['shown']&(img['vertical']<=np.maximum(.25,.008*dist))
        q.update(history=int(old.sum()),credit=int(usable.sum()),data=int((hit&available).sum()),
            missingData=int((hit&~available).sum()),built=int(suitable.sum()),settled=int(settled.sum()),
            delay=int((hit&available&~usable).sum()),eyeClear=float(-check[2]),
            underError=float(abs(check[2]+cam[3])),native=int((usable&hit&(dist<=32)).sum()))
        q['ratio']=float(q['credit']/q['hits']) if q['hits'] else None
        img.update(credit=usable,available=available,top=np.where(img['shown'].any(0),img['shown'].argmax(0),n),
             depth=out[:,:,1].copy(),refDepth=dist*np.divide(out[:,:,1],out[:,:,0],out=np.ones_like(dist),where=out[:,:,0]!=0))
        return q,v,img
