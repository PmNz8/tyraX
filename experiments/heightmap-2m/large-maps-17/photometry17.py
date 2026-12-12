"""Check separate light terms on the actual optical GS images against world data.

The prediction includes the capped terrain, palette and morphing. Exclude the
central rider rectangle, buildings and distant fog by fixed geometry rules,
without conditioning the sample on any of the measured pixel values.
"""
import numpy as np
from collections import defaultdict
from functools import lru_cache
from visual17 import sources,frame,read_json,RESULTS,save,project,replay,q,BAKE,SCENERY
from stability17 import selected,trace,locate,reference,Y
from lightproof17 import palette,openmap
from appearance17 import dist
from rollup16 import series

VISITS={'albedo':'albedo','local':'local','sun':'sun','C17':'full'}
TESTS=[('normal','local','albedo'),('ridge','sun','local'),('sky','C17','sun')]
@lru_cache(maxsize=4)
def maps(name):
    cells,deck=palette(name)
    return cells,deck.astype(float)

def at(r,u,v):
    # Centre of the 3x3 neighbourhood. The array origin is the upper left.
    return (np.arange(-1,2)+np.rint(v).astype(int)[:,None])[:,:,None],(np.arange(-1,2)+np.rint(u).astype(int)[:,None])[:,None,:]

def inside(u,v,d):
    return ((u>5)&(u<442)&(v>5)&(v<442)&(d>=8)&(d<=210)&
            ((u<72)|(u>376)|(v<140)|(v>434)))

def predicted(r,cut,corners,w,mode):
    pos,take=np.unique(corners.ravel(),return_inverse=True)
    colors,_=reference(r,cut,*maps(mode),np.column_stack((pos>>16,pos&65535)))
    return np.sum(w*(colors@Y)[take.reshape(corners.shape)],axis=1)

def image_samples(data,k,weighted):
    r=data['C17']['rows'][k]
    prev=data['C17']['rows'][k-1]
    if r['submitted'] or prev['submitted']:return None
    sim=replay()
    q.rebuild(sim,r,None)
    tiles=sim.draw
    cut=selected(tiles,r)
    x,z,y,t=trace(sim,tiles,r)
    i,d,h,c,w=locate(tiles,x,z)
    u,v,depth=project(r,x[i],z[i],h)
    u+=224;v=224-v
    visible=inside(u,v,depth)
    if not visible.any():return None
    iy,ix=at(r,u[visible],v[visible])
    estimate={key:predicted(weighted,cut,c[visible],w[visible],mode) for key,mode in VISITS.items()}
    measure={key:(frame(data,key,k)[iy,ix,:3]@Y).mean((1,2)) for key in data}
    return np.column_stack([np.full(len(iy),k),x[i][visible],z[i][visible],depth[visible],
                           *estimate.values(),*measure.values()])

def scores(x,y):
    err=y-x
    strong=abs(x)>=4
    return dict(n=len(x),correlation=float(np.corrcoef(x,y)[0,1]),bias=float(err.mean()),
        absoluteError=dist(abs(err)),strong=int(strong.sum()),
        sameSign=int((strong&(np.sign(x)==np.sign(y))).sum()),
        predicted=float(x.mean()),observed=float(y.mean()))

def analyse(s):
    raw=s[:,4:8].T;gs=s[:,8:].T
    pred=dict(zip(VISITS,raw))
    actual=dict(zip([*VISITS,'flat'],gs))
    values={label:scores(pred[a]-pred[b],actual[a]-actual[b]) for label,a,b in TESTS}
    values['flat']=scores(pred['C17'],actual['flat'])
    return values

def points(data,ticks):
    # The field around the flat-plane target is traversed by the camera.
    # Inspect the same XZ sample repeatedly in different optical frames.
    xx,zz=np.meshgrid(np.arange(16448,16642,8),np.arange(11480,11914,8))
    bypoint=defaultdict(list)
    sim=replay()
    for k in ticks:
        r=data['C17']['rows'][k]
        if r['submitted']:continue
        q.rebuild(sim,r,None)
        i,d,h,c,w=locate(sim.draw,xx.ravel(),zz.ravel())
        x=xx.ravel()[i];z=zz.ravel()[i]
        u,v,depth=project(r,x,z,h)
        u+=224;v=224-v
        sel=inside(u,v,depth)&(h==0)&(depth>80)
        if not sel.any():continue
        iy,ix=at(r,u[sel],v[sel])
        def lum(key):return (frame(data,key,k)[iy,ix,:3]@Y).mean((1,2))
        shade=lum('sun')/np.maximum(lum('local'),1.)
        for i,j,ratio in zip(x[sel],z[sel],shade):bypoint[int(i),int(j)].append([k,float(ratio)])
    direct=openmap(BAKE/'field.bin','u1',4)
    lit=openmap(BAKE/'sun.rgb','u1',3)
    normal=openmap(BAKE/'local.rgb','u1',3)
    out=[]
    for (x,z),readings in sorted(bypoint.items()):
        if len(readings)<3:continue
        v,u=z//2,x//2
        reference=float((lit[v,u]@Y)/(normal[v,u]@Y))
        a=np.array([p[1] for p in readings])
        out.append(dict(x=x,z=z,solar=float(direct[v,u,0])/255,source=reference,
                        samples=len(a),observed=float(a.mean()),range=float(np.ptp(a)),
                        sd=float(a.std()),first=readings[0][0],last=readings[-1][0]))
    assert out
    series(RESULTS/'tables/plane17.csv',out)
    return dict(positions=len(out),samples=sum(i['samples'] for i in out),
                sourceToGS=scores(np.array([i['source'] for i in out]),np.array([i['observed'] for i in out])),
                sd=dist([i['sd'] for i in out]),range=dist([i['range'] for i in out]),
                widest=max(out,key=lambda a:a['range']))

def run():
    report={};all_points=[];raw={}
    for name in SCENERY:
        view=read_json(RESULTS/'visual17/stills'/(name+'.json'))
        data=sources([view['sources'][k]['arm'] for k in [*VISITS,'flat']],view['label'])
        assert all(t['hash']==view['sources'][k]['sha256'] for k,t in data.items())
        valid=view['matched']
        rows=data['C17']['rows']
        curve=read_json(RESULTS/data['C17']['arm']/'build.json').get('recovery17','off')
        weighted={}
        if curve!='off':
            from settling17 import CANDIDATES,Recovery
            sim=replay()
            history=Recovery(*CANDIDATES[curve])
            for row in rows:
                if row['pressure']:q.rebuild(sim,row,None)
                value=history.step(row,selected(sim.draw if row['pressure'] else None,row))
                if row['k'] in valid:weighted[row['k']]=value
        samples=[x for k in valid if (x:=image_samples(data,k,weighted.get(k,rows[k]))) is not None]
        if not samples:continue
        rows=np.concatenate(samples)
        all_points.append(rows)
        report[name]=dict(matched=len(valid),sampled=len(samples),scores=analyse(rows))
        raw[name]=rows
        if name=='plane':report[name]['tracked']=points(data,valid)
        print(name,len(samples),len(rows),[round(a['correlation'],3) for a in report[name]['scores'].values()],flush=True)
    report['all']=analyse(np.concatenate(all_points))
    report['columns']=['k','x','z','depth',*['predicted_'+k for k in VISITS],*['GS_'+k for k in VISITS],'GS_flat']
    save(RESULTS/'tables/photometry17.json',report)
    np.savez_compressed(RESULTS/'tables/photometry17.npz',**raw)
    print(report['all'],report['plane']['tracked'],flush=True)

if __name__=='__main__':run()
