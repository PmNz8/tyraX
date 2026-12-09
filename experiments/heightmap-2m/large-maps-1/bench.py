"""Run a predeclared group or a named configuration. One process and one case at a time."""
from pathlib import Path
import argparse,sys,gzip,json,psutil,platform,time,hashlib
import numpy as np
from simulation import Simulation,tick
from observe import Observer,mesh
from layout import CFG,budget,STEP,HOME
from routes import samples,bake,domain
from pages import sha
TRI=CFG['triangles'];RAM=CFG['chargedBytes']
def case(s='view',p=32,io='disc',r=4096,t=0,b=0,route='turn',w=32768):
    return dict(strategy=s,p=p,io=io,radius=r,tri=TRI[t],ram=RAM[b],route=route,world=w)
def ident(c):
    return '{route}-{strategy}{p}-{io}-w{world}-r{radius}-t{tri}-b{ram}'.format(**c)
def group(name):
    if name=='screen':
        for s in CFG['screen']:
            for p in (32,64):
                for io in ('ideal','disc','slow'):
                    yield case(s,p,io)
                yield case(s,p,t=1,b=1)
                yield case(s,p,t=2,b=2)
        return
    from campaign import matrix
    yield from matrix(name)
def summary(a):
    if not len(a):return dict(n=0)
    return dict(n=len(a),mean=float(np.mean(a)),p50=float(np.median(a)),
        p95=float(np.percentile(a,95)),p99=float(np.percentile(a,99)),max=float(np.max(a)))
def dump(path,d):
    path.parent.mkdir(exist_ok=True,parents=True)
    s=json.dumps(d,allow_nan=False,default=lambda v:v.item(),separators=(',',':'))+'\n'
    tmp=path.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(s.encode(),compresslevel=5,mtime=0) if path.suffix=='.gz' else s.encode())
    tmp.replace(path)
def read(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_text())
def run(root,out,c,obs,poses,core=None,callback=None):
    start=tick()
    name=ident(c);dom=domain(c['world'])
    sim=Simulation(root,c,dom,core)
    quality=[];frames=[];vectors={k:[] for k in ('vertical','depth','sky')}
    selected=samples(poses);previous=None
    for i,pose in enumerate(poses):
        t=sim.update(i,pose)
        if sim.collision is not None:
            err=abs(sim.collision-(pose[2]-pose[3]))
            assert err<=CFG['numeric']['heightMetres'],(c,i,pose,sim.collision,err)
            t['collisionError']=err
        if i in selected:
            st=tick()
            draw=mesh(sim.tiles,sim.grids,sim.media.base)
            q,vals,images=obs.compare(draw,pose,c['radius'],dom)
            q['frame']=i
            for key,arr in vals.items():
                vectors[key].append(arr)
                if len(arr):
                    data=summary(arr)
                    for tag in ('max','p95','p99','mean'):q[key+'_'+tag]=data[tag]
            q['ratio']=float(q['credit']/q['hits']) if q['hits'] else None
            if previous is not None and pose[:6]==previous[0]:
                a=previous[1];b=images['credit'];q['fixedPixelChanges']=int((a!=b).sum())
                q['fixedRegressions']=int((a&~b).sum())
            previous=pose[:6],images['credit']
            t['observeNs']=tick()-st
            quality.append(q)
            if callback:callback(i,sim,images,q)
        frames.append(t)
    tail=sim.finish()
    keys=sorted(set().union(*frames))
    data=[[int(f[k]) if k!='collisionError' else f[k] for k in keys] for f in frames]
    tot={k:sum(f[k] for f in frames) for k in keys}
    tail['useful']=tot.get('bytes',0)-tot.get('waste',0)-tail['unused']-tail['outstanding']
    assert tail['useful']>=0
    metrics={}
    for key,v in vectors.items():
        metrics[key]=s=summary(np.concatenate(v))
        if s['n']:
            qq=max(quality,key=lambda a:a.get(key+'_max',-1))
            s.update(frame=qq['frame'],pixel=qq.get(key+'Pixel',qq['skyAt']))
            if key!='sky':s.update(X=qq[key+'X'],Z=qq[key+'Z'])
    events=[]
    for i,pose in enumerate(poses):
        if not pose[-1]:continue
        end=next((k for k in range(i+1,len(poses)) if poses[k][-1]),len(poses))
        qq=[a for a in quality if i<=a['frame']<end and a['hits']]
        ok=lambda q:q['ratio']>=CFG['visible']['target']
        target=next((a for a in qq if a['frame']==i+CFG['visible']['steps']),None)
        events.append(dict(name=pose[-1],frame=i,stop=end,at30=target and target['ratio'],
            first=next((a['frame']-i for a in qq if ok(a)),None),
            throughEnd=next((a['frame']-i for j,a in enumerate(qq) if all(map(ok,qq[j:]))),None),
            last=qq[-1]['ratio'] if qq else None,observations=len(qq)))
    hits=sum(a['hits'] for a in quality)
    ratio=sum(a['credit'] for a in quality)/max(1,hits)
    rec=dict(config=c,memory=sim.mem,tail=tail,columns=keys,updates=data,samples=quality,events=events,
        errors=metrics,score=ratio,seconds=(tick()-start)/1e9,processPeak=psutil.Process().memory_info().peak_wset)
    print(name,len(poses),'%.1f%%'% (100*ratio),[round(a['last']*100,1) if a['last']!=None else '-' for a in events],
        'reads',tot.get('reads',0),'ms',round(tot['hostNs']/1e6/len(poses),3),'s',round(rec['seconds'],2),flush=True)
    if out:dump(out/'raw'/(name+'.json.gz'),rec)
    return rec
def verify(root):
    m=read(HOME/'data/pages.json')
    for f,k in [('pages32.bin','32'),('pages64.bin','64'),('base.f32','base')]:
        assert sha(root/f)==m[k]['sha256']
        if k!='base':assert read(root/'pages.json')[k]['levels']==m[k]['levels']
    assert sha(root/'gen/H2-32768.f32')==read(HOME/'data/master.json')['sha256']
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('work',type=Path);parser.add_argument('group');parser.add_argument('out',type=Path)
    parser.add_argument('--force',action='store_true');parser.add_argument('--match',default='')
    parser.add_argument('--cpp',action='store_true')
    a=parser.parse_args();root=a.work;out=a.out
    if a.group=='verify':verify(root);print('Input digests OK');return
    obs=Observer(root)
    if a.group=='check':
        from checks import checks
        dump(out/'checks.json',checks(root,obs));return
    cpp=None
    if a.cpp:
        from compare import Core
        cpp=Core(root)
    cases=list({ident(c):c for c in group(a.group)}.values())
    dump(out/(a.group+'.json'),cases)
    for c in cases:
        key=ident(c)
        if a.match not in key:continue
        path=out/'raw'/(key+'.json.gz')
        if path.exists() and not a.force:
            assert read(path)['config']==c
            continue
        poses=bake(obs.src,c['route'])
        dump(out/'cameras'/(c['route']+'.json.gz'),poses)
        run(root,out,c,obs,poses,cpp)
if __name__=='__main__':main()
