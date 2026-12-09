"""Serial wall intervals on the host. Replay correctness checks follow each stopped timer."""
from views import scene
from campaign import *
from datetime import datetime
import subprocess,platform,PIL
def timed(src,work,out):
    conf=PLAN['timing']
    assert __debug__ and conf['warm']==1
    assert not [p for p in psutil.process_iter(['name']) if 'pcsx2' in str(p.info['name']).lower()]
    obs=Atlas(src,work)
    cases={label:scene(label) for label in conf['routes']}
    inp={rt:poses(rt,obs.src) for rt,k in cases.values()}
    checks={(a,l):raw(out,a,r,**kw)['trace']['crc'] for a in GROUP for l,(r,kw) in cases.items()}
    desc=dict(start=datetime.now().isoformat(),clock=time.get_clock_info('perf_counter').resolution,
        cpu=platform.processor(),platform=platform.platform(),processorCount=psutil.cpu_count(),
        compiler=subprocess.check_output(['g++','--version']).decode().splitlines()[0],
        encoder=subprocess.check_output(['ffmpeg','-version']).decode().splitlines()[0],
        python=sys.version,numpy=np.__version__,psutil=psutil.__version__,pillow=PIL.__version__)
    points=[];names='wallNs hostNs selectNs ioNs decisionNs bakeNs boundNs packNs triangles prepared blendVertices sourceReads planeTests discarded overflowExtra counts countCells effectiveBytes'.split()
    for rep in range(-1,conf['repeats']):
        for offset in range(3):
            arm=GROUP[(rep+offset)%3]
            for label,(rt,kw) in cases.items():
                sim=runtime(src,work,arm,rt,inputs(arm,rt,**kw));rows=[]
                for i,p in enumerate(inp[rt]):
                    a=tick()
                    t=advance(sim,i,p,rt,False)
                    b=tick()
                    assert zlib.crc32(sim.output)==checks[arm,label][i]
                    t['wallNs']=b-a
                    t['effectiveBytes']=96*(t['triangles']+t['discarded'])
                    rows.append([t[k] for k in names])
                sim.finish()
                points.append(dict(rep=rep,arm=arm,label=label,values=rows))
            print(rep,arm,datetime.now().isoformat(),flush=True)
    desc['end']=datetime.now().isoformat()
    dump(out/'host.json.gz',dict(code=code(),driver=sha(HOME/'timing4.py'),names=names,versions=desc,samples=points))
if __name__=='__main__':timed(*map(Path,sys.argv[1:4]))
