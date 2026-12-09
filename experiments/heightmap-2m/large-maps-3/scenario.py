"""Immutable camera poses and input-only reference distances. No runtime access."""
from pathlib import Path
import sys,hashlib,json,math,ctypes as C,os,numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
B=HERE.parent/'large-maps-2'
O=HERE.parent/'large-maps-1'
sys.path[:0]=[str(B),str(O)]
from common import CFG,Judge,read,dump,STEP,ground,domain,summary
from schedule import finalist
from pages import sha
P=read(HERE/'protocol.json')
MASTER=read(O/'data/master.json')['sha256']
def digest(*data):
    h=hashlib.sha256()
    for part in data:
        raw=part if isinstance(part,bytes) else json.dumps(part,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        h.update(len(raw).to_bytes(8,'little'));h.update(raw)
    return h.hexdigest()
def route(rt,src):
    if (B/'results/cameras'/(rt+'.json.gz')).exists():
        return read(B/'results/cameras'/(rt+'.json.gz'))
    poses=[]
    def add(x,z,h,y,p,vx,vz,label):
        poses.append([x,z,ground(src,x,z)+h,h,y,p,vx,vz,label])
    dt=1001/60000
    if rt=='arc':
        for i in range(541):
            t=max(0,min(i-120,360))*dt
            x=25012+12*t;z=10704+9*t
            yaw=45 if i<12 else 225 if i<24 else 45 if i<36 else 35+min(i-36,84)*1.5
            pitch=14+min(i,90)*.76 if i<90 else max(12,82.4-(i-90)*.31)
            h=42-max(0,min(1,(i-120)/360))*40.2
            add(x,z,h,yaw,pitch,12 if 120<=i<480 else 0,9 if 120<=i<480 else 0,
                {0:'riseView',12:'reverse',24:'retract',36:'sweep',120:'moderate',480:'ground'}.get(i,''))
    elif rt=='crossing':
        # Coordinates and motion were fixed before testing any selector on this track.
        rng=np.random.default_rng(P['seed'])
        x=7860+float(rng.uniform(-15,15));z=10503+float(rng.uniform(-15,15))
        for i in range(781):
            heading=125+54*math.sin(i/142);speed=16 if i<660 else 0
            vx=speed*math.cos(math.radians(heading));vz=speed*math.sin(math.radians(heading))
            h=2+27*(1+math.cos(min(660,i)*math.pi/660))
            add(x,z,h,heading+(180 if 270<=i<347 else 0),21+12*math.sin(i/90),vx,vz,
                {0:'enter',270:'lookBack',347:'resume',660:'stop'}.get(i,''))
            x+=vx*dt;z+=vz*dt
    assert poses,rt
    return poses
def tracks():
    for rt in P['suite']+P['extra']:yield rt,4096,32768
    for r in (512,1024,2048):yield 'turn',r,32768
    for w in CFG['worldMetres']:yield 'scale',512,w
def posekey(p,r,dom):return (p[0],p[1],p[2],math.radians(p[4]),math.radians(p[5]),r,*dom)
class Atlas(Judge):
    def __init__(self,src,work):
        super().__init__(src,work/'control')
        self.folder=work/'refs';self.folder.mkdir(exist_ok=True)
        self.index={}
    def bind(self,rt,r,w,n=48,create=False,indices=None):
        poses=route(rt,self.src);dom=domain(w)
        keys=list(dict.fromkeys(posekey(poses[i],r,dom) for i in (range(len(poses)) if indices is None else indices)))
        token=digest(MASTER,P['contract'],sha(O/'oracle.cpp'),sha(B/'build.py'),sha(HERE/'scenario.py'),keys,n)
        f=self.folder/(token+'.npy')
        if not f.exists() and create:
            tmp=f.with_suffix('.partial')
            buf=np.lib.format.open_memmap(tmp,mode='w+',dtype='f8',shape=(len(keys),n,n,2))
            def project(i):
                buf[i]=self.trace(self.src,keys[i],n)[0][:,:,:2]
            with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(project,range(len(keys)),buffersize=32))
            buf.flush();del buf;tmp.replace(f)
        self.table=np.load(f,mmap_mode='r')
        assert self.table.shape==(len(keys),n,n,2)
        self.index={k:j for j,k in enumerate(keys)}
        self.n=n;self.refid=token
        return poses
    def reference(self,pose,n):
        if not self.index:return super().reference(pose,n)
        assert n==self.n
        a=np.zeros((n,n,6),'<f8');a[:,:,:2]=self.table[self.index[pose]]
        return a
if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4])
    assert sha(src/'gen/H2-32768.f32')==MASTER
    obs=Atlas(src,work)
    for rt,r,w in tracks():
        p=obs.bind(rt,r,w,create=True);dump(out/'cameras'/(rt+'.json.gz'),p)
        print(rt,r,w,len(obs.index),obs.refid[:12],flush=True)
    for rt,(a,b) in P['visual'].items():
        obs.bind(rt,4096,32768,144,True,range(a,b))
        print(rt,144,len(obs.index),flush=True)
