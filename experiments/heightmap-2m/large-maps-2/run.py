"""Common PC runner for archived guard controls and new cuts."""
from common import *
from simulation import Simulation,page,support
from collections import Counter
import psutil,argparse
tick=time.perf_counter_ns

class History:
    def __init__(self):
        self.open={};self.done=[]
    def record(self,i,sim,stats,old):
        wanted=sim.wanted;state=sim.state;cache=sim.media
        duration=sim.cfg['steps']
        current=set(wanted)
        for k in list(self.open):
            if k not in current:self.done.append([*self.open.pop(k),i,0])
        for k in wanted:
            if k not in self.open:self.open[k]=[list(k),i,-1,-1,-1,-1]
            row=self.open[k]
            key=page(k,64) if old else sim.bank(k)
            if key in cache.cache and row[2]<0:row[2]=i
            if k in state:
                if row[3]<0:row[3]=row[4]=i
                if state[k]==duration:
                    if row[5]<0:row[5]=i
                    continue
                reason='continuity'
            elif key not in cache.cache:
                if key in cache.jobs:reason='transfer'
                elif len(cache.cache)>=cache.mem['pages'] and len(cache.pins)>=len(cache.cache):
                    reason='fence' if cache.retire else 'noPage'
                else:reason='queue'
            elif old:
                if len(state)>=sim.mem['cap']:reason='oldCut'
                elif stats['prepared']>=4:reason='work'
                else:reason='support'
            else:reason=sim.wait.get(k,'support')
            stats['wait_'+reason]+=1
    def close(self,n):return self.done+[[*r,n,1] for r in self.open.values()]
def events(poses,quality,frames):
    out=[]
    ii=[i for i,t in enumerate(poses) if t[-1]]+[len(poses)]
    for i,end in zip(ii,ii[1:]):
        qq=[a for a in quality if i<=a['frame']<end and a['hits']]
        at=next((x for x in qq if x['frame']==i+30),{})
        e=dict(label=poses[i][-1],start=i,end=end,at30=at.get('ratio'),last=qq[-1]['ratio'] if qq else None,
            waits={k:sum(f[k] for f in frames[i:min(end,i+31)])for k in
                ('wait_transfer','wait_queue','wait_fence','wait_noPage','wait_oldCut','wait_support','wait_work','wait_continuity')})
        for key in ('data','built','settled','credit'):
            ok=lambda x:x[key]>=.95*x['hits']
            e[key]=next((x['frame']-i for x in qq if ok(x)),None)
            e[key+'30']=at[key]/at['hits'] if at else None
            if key=='credit':
                e['through']=next((x['frame']-i for j,x in enumerate(qq) if all(map(ok,qq[j:]))),None)
        e['lag']=e['credit']-e['data'] if None not in (e['credit'],e['data']) else None
        e['collision']=next((j-i for j in range(i,end) if not frames[j]['collisionWait']),None)
        out.append(e)
    return out
def run(src,work,c,judge,out=None,shots=None,native=False):
    old=c['strategy'] in ('view','axis')
    dom=domain(c['world'])
    poses=cameras(c['route'],judge.src)
    if old:sim=Simulation(src,c,dom)
    else:
        from surface import Cut
        sim=Cut(src,work,c,dom,native)
    sample=samples(poses);frames=[];quality=[];h=History();previous=None;oldGrid={}
    vectors=dict(vertical=[],depth=[],sky=[]);start=tick()
    for i,pose in enumerate(poses):
        t=sim.update(i,pose)
        if sim.collision is not None:
            err=abs(sim.collision-(pose[2]-pose[3]))
            assert err<=1e-4
            t['collisionError']=err
        h.record(i,sim,t,old)
        if old:
            delta=0.
            for k,(g,_) in sim.grids.items():
                if k in oldGrid and oldGrid[k] is not g:
                    delta=max(delta,float(np.max(abs(g-oldGrid[k]))))
                oldGrid[k]=g
            for k in oldGrid.keys()-sim.grids.keys():del oldGrid[k]
            t['motion']=delta
            t['storedTriangles']=t['triangles']
            t['newSamples']=81*t['prepared']
        if i in sample:
            st=tick()
            draw=mesh(sim.tiles,sim.grids,sim.media.base) if old else sim.draw
            q,vals,img=judge.assess(draw,pose,c['radius'],dom,sim.media.cache)
            q['frame']=i;q['collision']=not bool(t['collisionWait'])
            q['admit']=bool(q['collision'] and q['eyeClear']>=.1 and q['underError']<=.25)
            for key,arr in vals.items():
                vectors[key].append(arr)
                if len(arr):
                    v=summary(arr)
                    for tag in ('max','p95','p99','mean'):q[key+'_'+tag]=v[tag]
            if previous is not None and pose[:6]==previous[0]:
                a,b=previous[1:]
                q['skyMotion']=int(abs(a-img['top']).max())
                q['flicker']=int((b!=img['credit']).sum())
            previous=pose[:6],img['top'],img['credit']
            t['observeNs']=tick()-st
            quality.append(q)
        if shots:shots(i,sim,judge,pose,dom,old)
        frames.append(t)
    tail=sim.finish()
    keys=sorted(set().union(*frames))
    data=[[float(t[k]) if k in ('motion','collisionError','areaError','endpointError') else int(t[k]) for k in keys]for t in frames]
    tail['useful']=sum(f['bytes']-f['waste']for f in frames)-tail['unused']-tail['outstanding']
    assert tail['useful']>=0
    metrics={}
    for k,v in vectors.items():
        metrics[k]=s=summary(np.concatenate(v))
        if s['n']:
            qq=max(quality,key=lambda a:a.get(k+'_max',-1))
            s.update(frame=qq['frame'],pixel=qq.get(k+'Pixel',qq['skyAt']))
            if k!='sky':s.update(X=qq[k+'X'],Z=qq[k+'Z'])
    ev=events(poses,quality,frames)
    ratio=sum(a['credit'] for a in quality)/max(1,sum(a['hits'] for a in quality))
    rec=dict(config=c,memory=sim.mem,tail=tail,columns=keys,updates=data,samples=quality,events=ev,
        errors=metrics,score=ratio,seconds=(tick()-start)/1e9,processPeak=psutil.Process().memory_info().peak_wset,
        lifetimes=h.close(len(poses)))
    print(name(c),len(poses),'%.2f%%'%(100*ratio),sum((e['at30'] or 0)>=.95 for e in ev),'/',len(ev),
          'end',round(100*(ev[-1]['last'] or 0),1),'tris',max(f['triangles'] for f in frames),'reads',sum(f['reads']for f in frames),
          'motion',round(max(f['motion']for f in frames),2),'s',round(rec['seconds'],1),flush=True)
    if out:
        dump(out/'raw'/(name(c)+'.json.gz'),rec)
        dump(out/'cameras'/(c['route']+'.json.gz'),poses)
    return rec
def group(label):
    if label=='diagnosis':
        for mode in ('view','axis'):
            for b in (0,2):
                for io in ('disc','ideal'):yield case(mode,b=b,io=io)
                yield case(mode,'start',b)
        return
    from schedule import matrix
    yield from matrix(label)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path);p.add_argument('work',type=Path);p.add_argument('out',type=Path);p.add_argument('labels',nargs='+')
    p.add_argument('--force',action='store_true');p.add_argument('--match',default='');p.add_argument('--native',action='store_true')
    a=p.parse_args()
    obs=Judge(a.src,a.work)
    for label in a.labels:
        cases=list({name(c):c for c in group(label)}.values())
        dump(a.out/(label+'.json'),cases)
        for c in cases:
            if a.match not in name(c):continue
            path=a.out/'raw'/(name(c)+'.json.gz')
            if path.exists() and not a.force:
                assert read(path)['config']==c
                continue
            try:run(a.src,a.work,c,obs,a.out,native=a.native)
            except OverflowError as error:
                print('REJECT',name(c),error,flush=True)
                dump(a.out/'rejected'/(name(c)+'.json'),dict(config=c,overrun=list(error.args[0])))
                if label not in ('screen','focus','trade','qualification'):raise
