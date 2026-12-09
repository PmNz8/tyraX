"""Small independent release, replay, equality and topology witnesses."""
from qualify import *
from proof import incidence,media,controls
from common import name as oldname
import subprocess,platform,PIL
def instrument(work):
    folder=work/'diagnostics';dest=folder/'n1';dest.mkdir(parents=True,exist_ok=True)
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-ffp-contract=off','-static','-shared',
                    'topology.cpp','-o',str(dest/'engine.dll')],cwd=HERE,check=True)
    return folder
def test(src,work,out):
    dst=instrument(work)
    obs=Atlas(src,work)
    info=dict(code=sourceid(),test=digest(sha(HERE/'assurance.py'),sha(HERE/'topology.cpp')),media=media(src),
        controls=controls(src,work/'control',obs),cases={},versions=dict(python=sys.version,numpy=np.__version__,
        pillow=PIL.__version__,psutil=psutil.__version__,platform=platform.platform(),cpu=platform.processor(),
        compiler=subprocess.check_output(['g++','--version']).decode().splitlines()[0],
        encoder=subprocess.check_output(['ffmpeg','-version']).decode().splitlines()[0]))
    stream=np.empty((32768,3,8),'f4')
    for rt,kws,limit in [('turn',{},318),('arc',{},150),('edge',{},442),('jitter',{},204),('arc',dict(cap=3000),120)]:
        poses=route(rt,obs.src)[:limit]
        for arm in ARMS:
            c=variant(arm,rt,**kws)
            sim=Run(src,dst,c);lib=sim.lib
            lib.closed.argtypes=[C.c_void_p,C.c_void_p,C.c_int]
            scratch=np.empty_like(sim.builder.tiles)
            views={};ready=[];plans=[];phase=[];output=[];overflow=0
            extra={i+j for i,p in enumerate(poses) if p[-1] for j in (0,1,7,8,15,16,30)}
            if arm in ('B1','F1'):tape=[]
            else:
                natural=sim.media.service
                # Lock the allowed sequence, while still running the actual allocator, token and pin checks.
                def checked(i,*args):
                    cache=natural(i,*args)
                    assert tuple(sorted(cache))==tape[i]
                    return cache
                sim.media.service=checked
            for i,p in enumerate(poses):
                t=sim.update(i,p)
                if arm in ('B1','F1'):tape.append(tuple(sorted(sim.media.cache)))
                ready.append(digest(tuple(sim.media.cache),tuple(sim.media.jobs.items())))
                plans.append(digest(sim.wanted));phase.append(digest(tuple(sim.logical.items())))
                output.append(zlib.crc32(sim.output))
                overflow+=int(t['discarded']>0)
                if i not in extra and i%47 and i!=len(poses)-1:continue
                n=lib.closed(stream.ctypes.data,scratch.ctypes.data,len(stream))
                report=incidence(stream[:n])
                assert n==t['storedTriangles']
                if t['discarded']:assert n<=81*32
                views[i]=dict(report,submitted=len(sim.output),fallback=int(t['discarded']>0),work=t['blendVertices'])
            fixed=dict(ready=digest(ready),plans=digest(plans),phase=digest(phase))
            if arm in ('B1','F1'):base=fixed
            else:assert base==fixed
            sim.finish()
            info['cases'][spool(arm,c)]=dict(frames=len(poses),tape=fixed,records=digest(output),
                 snapshots=views,overflows=overflow,id=digest(sourceid(),c,poses,info['test']))
        print('closed',rt,kws,flush=True)
    dump(out/'assurance.json.gz',info)
if __name__=='__main__':test(*map(Path,sys.argv[1:4]))
