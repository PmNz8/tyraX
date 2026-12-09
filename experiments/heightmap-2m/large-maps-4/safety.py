"""Independent manifold, negative-control and stopped-player checks."""
from campaign import *
from proof import incidence,controls,media
import subprocess
def below(draw,x,z):
    a=draw
    tiles=a[(a[:,0]<=x)&(x<=a[:,0]+4*a[:,2])&(a[:,1]<=z)&(z<=a[:,1]+4*a[:,2])]
    assert len(tiles)
    y=[ground(t[4:29].reshape(5,5),2*(x-t[0])/t[2],2*(z-t[1])/t[2]) for t in tiles]
    assert max(y)-min(y)<=.001
    return y[0]
def player(src,work,out):
    all={}
    for label in ('lap','exchange','walk','walk3000','relief'):
        rt='walk' if label=='walk3000' else label
        cap=3000 if label=='walk3000' else 7168
        for arm in GROUP:
            obs=Atlas(src,work);ps=poses(rt,obs.src)
            c=inputs(arm,rt,cap=cap);sim=runtime(src,work,arm,rt,c);rows=[]
            x,z,y,h=ps[0][:4]
            prior=0.;start=False;seen=set()
            for i,base in enumerate(ps[:210 if rt=='relief' else 150]):
                # Only this tick's stick and view. Read intent even when the previous tick was denied.
                yaw,pitch,vx,vz,event=base[4:]
                p=[x,z,y,h,yaw,pitch,vx,vz,event]
                t=advance(sim,i,p,rt);t['x']=x;t['z']=z;t['y']=y
                assert abs(below(sim.draw,x,z)-sim.under)<.001
                nx=x+vx*1001/60000;nz=z+vz*1001/60000
                stop=reason(sim,t,p)
                # Read only resident collision, before handing a new position to the player.
                ny=sim.media.collision(nx,nz)
                floor=below(sim.draw,nx,nz)
                if ny is None:stop=stop or 'targetSource'
                elif abs(ny-floor)>.25 or ny+h-floor<.1:stop=stop or 'targetSurface'
                t['nextGap']=None if ny is None else abs(ny-floor)
                t['reason']=stop;t['blocked']=int(bool(stop));t['afterStart']=int(start and bool(stop))
                if not stop:
                    prior+=math.hypot(nx-x,nz-z)
                    x,z,y=nx,nz,ny+h
                    start=True
                t['distance']=prior
                if i in (0,15,30,45,75,120,149,154,209) or (i>0 and t['blocked']!=rows[-1]['blocked']):
                    q,img=Inspection(work).see(obs,sim,p,t)
                    seen.add(i)
                rows.append(dict(t))
            sim.finish()
            name=arm+'-'+label
            all[name]=dict(config=c,trace=cols(rows),observations=sorted(seen),end=[x,z,y])
            print(name,sum(t['blocked'] for t in rows),sum(t['afterStart'] for t in rows),round(prior,3),flush=True)
    dump(out/'player.json.gz',dict(cases=all,code=code(),driver=sha(HOME/'safety.py')))
def proof(src,work,out):
    obs=Atlas(src,work)
    info=dict(code=code(),test=sha(HOME/'safety.py'),media=media(src),observer=controls(src,work/'control',obs),cases={})
    dst=work/'proof'/'n1';dst.mkdir(exist_ok=True,parents=True)
    subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-static','-shared',str(HERE/'topology.cpp'),'-o',str(dst/'engine.dll')],check=True)
    scratch=np.empty((657,54),'<f4');stream=np.empty((32768,3,8),'<f4')
    for rt,cap,stop in [('edge',3000,442),('turn',4500,320),('turn',3000,310),('arc',3000,300),
                        ('descent',3000,280),('flat',7168,302),('walk',3000,220),('swivel',7168,500)]:
        for arm in GROUP:
            c=inputs(arm,rt,cap=cap);sim=runtime(src,work if arm=='C1' else dst.parent,arm,rt,c)
            sim.lib.closed.argtypes=[C.c_void_p,C.c_void_p,C.c_int]
            ps=poses(rt,obs.src)[:stop];frames={};pending=0;flips=0
            ref=raw(out,arm,rt,cap=cap)['trace']
            for i,p in enumerate(ps):
                t=sim.update(i,p)
                assert zlib.crc32(sim.output)==ref['crc'][i]
                flips+=int(t['flip']>0)
                if not (i%37==0 or p[-1] or i==len(ps)-1 or
                        (t['discarded'] and pending<2) or (t['flip'] and flips<=4)):continue
                n=sim.lib.closed(stream.ctypes.data,scratch.ctypes.data,len(stream))
                report=incidence(stream[:n]);assert n==t['storedTriangles']
                pending+=int(t['discarded']>0)
                frames[i]=dict(report,sent=t['triangles'],trimmed=int(t['discarded']>0),projected=t['projected'],flip=t['flip'])
            sim.finish()
            info['cases'][arm+'-'+rt+str(cap)]=frames
            print('Topology',arm,rt,cap,len(frames),flush=True)
    dump(out/'proof.json.gz',info)
if __name__=='__main__':
    args=list(map(Path,sys.argv[1:4]))
    if 'proof' not in sys.argv[4:]:player(*args)
    if 'player' not in sys.argv[4:]:proof(*args)
