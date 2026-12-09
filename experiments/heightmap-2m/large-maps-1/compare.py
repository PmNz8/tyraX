"""Replay both finalists with an independent C++ cut using only the shared media interface."""
import ctypes as C
import argparse,psutil,time
from pathlib import Path
import numpy as np
from simulation import Simulation
from routes import domain
from bench import read,dump,ident

def code(k):return ((k[0]+1)<<24)|(k[1]<<12)|k[2]
def coded(keys):return np.fromiter(map(code,keys),dtype='u4',count=len(keys))
published=np.dtype([('id','<u4'),('f','u1',5),('pad','u1',3),('a','<f4',(9,9))])
ready=np.dtype([('id','<u4'),('ptr',np.uintp)],align=True)
assert published.itemsize==336 and ready.itemsize==16
class Core:
    def __init__(self,root):
        self.dll=C.CDLL(str(root/'cut.dll'))
        self.dll.update.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_void_p]
        self.dll.update.restype=C.c_uint64
        self.stats=np.zeros(12,'<i4')
        self.pointers=(C.c_void_p*3)()
        self.pages=np.empty(256,ready)
        self.last=None
    def check(self,sim,pose,s):
        x,z,y,h,yaw,*_=pose
        a=np.array([int(x),int(z),int(h),int((yaw+22.5)//45)%8,sim.radius,*sim.domain,
            sim.mem['cap'],sim.p,int(sim.cfg['strategy']=='axis'),int(sim.cfg.get('guard',0)),int(x*1024),int(z*1024)],'<i4')
        assert sim.cfg['strategy'] in ('axis','view')
        n=len(sim.media.cache)
        for i,(k,(v,_,_)) in enumerate(sim.media.cache.items()):
            self.pages[i]=(code(k),v.ctypes.data)
        first=sim is not self.last
        ns=self.dll.update(a.ctypes.data,self.pages.ctypes.data,n,int(first),self.stats.ctypes.data,self.pointers)
        self.last=sim
        v,b,o,count,nt,stitched,extra,prep,wr,available,probes,commands=map(int,self.stats)
        assert [v,b,o,count,nt,prep,wr,available,commands]==[s[k] for k in ('nodeTests','supportTests',
            'requestedSplits','active','patches','prepared','surfaces','readySplits','packets')],(self.stats,s)
        assert s['triangles']==nt*32+extra and s['records']==(nt-stitched)*46+96*stitched+3*extra
        assert s['degenerates']==(nt-stitched)*12 and s['edgeTriangles']==extra
        def array(slot,n,t):
            return np.frombuffer((C.c_ubyte*(n*np.dtype(t).itemsize)).from_address(self.pointers[slot]),t)
        assert np.array_equal(array(0,o,'<u4'),coded(sim.wanted))
        assert np.array_equal(array(2,nt,'<u4'),coded(sim.tiles))
        if count:
            grids=array(1,count,published)
            assert np.array_equal(grids['id'],coded(sim.state))
            assert np.array_equal(grids['f'],np.array(list(sim.sig.values()),'u1'))
            ref=np.array([g for g,_ in sim.grids.values()],'<f4')
            assert np.array_equal(grids['a'].view('u4'),ref.view('u4'))
        s['cppNs']=int(ns);s['cppProbes']=probes;s['cppY']=count*81

def replay(root,out,key,core):
    a=read(out/'raw'/(key+'.json.gz'));c=a['config']
    sim=Simulation(root,c,domain(c['world']),core)
    cams=read(out/'cameras'/(c['route']+'.json.gz'))
    assert len(cams)==len(a['updates'])
    counters=[(j,k) for j,k in enumerate(a['columns']) if not k.endswith('Ns') and k!='collisionError']
    rows=[]
    for i,pose in enumerate(cams):
        s=sim.update(i,pose)
        for j,k in counters:assert s[k]==a['updates'][i][j],(i,k,s[k],a['updates'][i][j])
        if sim.collision is not None:assert abs(sim.collision-(pose[2]-pose[3]))<.0001
        rows.append([s['cppNs'],s['cppProbes'],s['cppY']])
    assert sim.finish().items()<=a['tail'].items()
    return dict(name=key,workspace=core.dll.workspace(),columns=['cppNs','cppProbes','bitwiseY'],
        updates=rows,processPeak=psutil.Process().memory_info().peak_wset)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path);p.add_argument('out',type=Path);p.add_argument('--match',default='')
    p.add_argument('--force',action='store_true')
    a=p.parse_args()
    core=Core(a.work)
    cases={ident(c):c for name in ('screen','probe','full','distance','guard') if (a.out/(name+'.json')).exists() for c in read(a.out/(name+'.json'))
           if c['strategy'] in ('view','axis')}
    for k in cases:
        f=a.out/'native'/(k+'.json.gz')
        if a.match not in k or (f.exists() and not a.force):continue
        print(k,flush=True)
        dump(f,replay(a.work,a.out,k,core))
