"""Short paired GS screen of fine texture energy next to a 16 m cell boundary."""
import sys
import numpy as np
from matrix17 import RESULTS,WORK,save,read_json,ready,run17
from visual17 import q,frame,metadata,OUT,sources,matched,put,replay,SIDE,sample
from appearance17 import Y

ARMS={'grainFern':'fern','grainMoss':'moss','grainHeath':'heath','grainFlat':'flat'}
SCENES={'plain':300,'rocky':360,'steppe':300,'home':228,'plane':210,'snow':210}

def prepare():
    from build17 import build,metadata as meta
    meta()
    for arm,style in ARMS.items():
        if (WORK/'builds'/arm/'build.json').is_file():continue
        flat=style=='flat'
        build(arm,'CX','full','fern' if flat else style,'1','3','1','74','1',
            '0' if flat else '1','flat' if flat else 'flight','brief')

def label(case):
    return case+'-trim_10_1_3_'+('1006' if case=='plain' else '1030')

def screen():
    for scene in SCENES:
        for a in ARMS:
            if a=='grainFlat' and scene!='plain':continue
            if not ready(a,label(scene)):run17.job('candidate',a,label(scene))

def spread(x):
    return dict(n=len(x),rms=float(np.mean(x*x)**.5),mean=float(x.mean()),p95=float(np.percentile(abs(x),95)))

def inspect():
    SIDE.update(ARMS)
    SIDE['grainFern']='C17'
    sim=replay()
    result={}
    for scene,target in SCENES.items():
        arms=[a for a in ARMS if ready(a,label(scene))]
        data=sources(arms,label(scene))
        ticks,other,panels=matched(data)
        assert len(ticks)>=3
        k=min(ticks,key=lambda j:abs(j-target))
        meta=dict(scene=scene,frame=metadata(data,k),ticks=ticks,mismatches=other,panels=panels,
                  inputs={s:a['hash'] for s,a in data.items()})
        meta['png']={s:put(frame(data,s,k),OUT/'kadry'/('trim-'+scene)/(str(k)+'-'+s+'.png')) for s in data}
        result[scene]=meta
        if scene!='plain':continue
        assert len(data)==4
        # The plain has 0 m elevation. The walker moves along X = 16,544
        # metres (a tile border). Project each tested pixel onto the flat
        # ground. Skip the rider and the horizon. Check both optical steps.
        j,i=np.mgrid[149:437,10:438]
        f=224*np.sqrt(3.)
        parts=[]
        for k in ticks:
            for h in (k-1,k):
                r=data['C17']['rows'][h]
                assert r['yaw']==90 and r['x']==16544 and not r['decor']
                tilt=np.radians(r['pitch'])
                d=r['eye']/(np.sin(tilt)+(j-223.5)*np.cos(tilt)/f)
                x=r['x']-(i-223.5)*d/f
                z=r['z']+d*(np.cos(tilt)-(j-223.5)*np.sin(tilt)/f)
                q.rebuild(sim,r,None)
                y=sample(sim.draw,x[::10,::10].ravel(),z[::10,::10].ravel())
                assert np.max(abs(y))<.0001
            keep=((abs(i-224)>50)|(j<212)|(j>398))&(d<45)
            x,z,d=x[keep],z[keep],d[keep]
            dist=np.minimum(abs((x+8)%16-8),abs((z+8)%16-8))
            def raster(name):
                return frame(data,name,k)[j[keep],i[keep],:3]@Y
            base=raster('flat')
            parts.append(np.stack([dist,d,*[128*(raster(s)-base)/np.maximum(24,base)
                                        for s in ('C17','moss','heath')]]).astype('f4'))
        dist,d,*levels=np.concatenate(parts,axis=1)
        measurements={}
        for values,name in zip(levels,('fern','moss','heath')):
            summary=[]
            for a,b in [(0,13),(13,28),(28,45),(0,45)]:
                on=(d>=a)&(d<b)
                bands=[[0,.125],[.125,.375],[.375,.875],[.875,1.875],[1.875,8.01]]
                numbers=[spread(values[on&(dist>=u)&(dist<v)]) for u,v in bands]
                contrast=numbers[0]['rms']/numbers[-1]['rms']
                print(name,a,b,round(contrast,4),*[round(v['rms'],3) for v in numbers],flush=True)
                summary.append(dict(depth=[a,b],bands=bands,statistics=numbers,edgeToInterior=contrast))
            measurements[name]=summary
        meta['measurements']=measurements
    save(RESULTS/'tables/trim17.json',result)
if __name__=='__main__':
    for op in sys.argv[1:] or ['prepare','screen','inspect']:
        {'prepare':prepare,'screen':screen,'inspect':inspect}[op]()
