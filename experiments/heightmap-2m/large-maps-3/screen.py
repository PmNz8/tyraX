"""Causal screening. No use of the held-out track or runtime timing claims."""
from runtime3 import *
from concurrent.futures import ProcessPoolExecutor
from parity import grid_check
def tryone(args):
    src,work,trial,c=args
    obs=Atlas(src,work);rt=c['route'];sim=Run(src,work,c)
    ps=obs.bind(rt,c['radius'],c['world'])
    probes={j+k for j,p in enumerate(ps) if p[-1] for k in (30,60)}
    bound={'long':3120,'descent':420 if trial.startswith('pick') else 3001}.get(rt,len(ps))
    rows=[];total=Counter();peak=Counter();bad=[];end=[];maxError=0.;tested=terminal=0
    for i,p in enumerate(ps[:bound]):
        t=sim.update(i,p)
        if i in probes or i==bound-1:
            q,vals,img=obs.assess(sim.draw,p,c['radius'],sim.domain,sim.media.cache)
            rows.append([i,q['ratio'],q['missingData'],q['tooCoarse'],q['incomplete'],q['native'],q['near'],q['edgeMax']])
        if trial.startswith('math') and (i in probes or i%9==0 or i<50):
            try:
                n,k,err=grid_check(sim);tested+=n;terminal+=k;maxError=max(maxError,err)
            except AssertionError as ex:
                error=float(str(ex));maxError=max(maxError,error)
                end.append([i,error])
        if t['relapse']:bad.append(i)
        for k in ('nodeTests','changedDecision','flip','reads','bytes','reloaded','discarded','unsafe','relapse',
                'collisionWait','triangles','blendVertices','newWrites','oldWrites','edgeWrites','parentWrites','transition',
                'pendingSurface','phaseReads','sourceReads','origin','residual','exception','scheduled','end1','end0','reused'):
            total[k]+=t[k];peak[k]=max(peak[k],t[k])
    sim.finish()
    return dict(trial=trial,config=c,n=bound,views=rows,total=total,peak=peak,relapse=bad,arithmeticFails=end,
                maxError=maxError,tested=tested,terminal=terminal,camera=obs.refid,code=version(),id=digest(c,obs.refid,version(),P))
def version():
    return digest([sha(HERE/s) for s in ('surface.hpp','picker.hpp','runtime3.py','bridge.cpp','build3.py','screen.py','scenario.py')],P['base'])
def trials():
    for model in range(5):
        for rt in ('turn','ridge','walk','long','descent','high','orient','jitter'):
            yield 'pick'+str(model),config(rt,model=model)
    for f in (False,'track',True,'guard'):
        for rt in ('pressure','descent','jitter','stress','high'):
            yield 'foot'+str(f),config(rt,foot=f)
    for m in range(3):
        for rt in ('turn','arc','ridge','edge','high','descent'):
            yield 'math'+str(m),config(rt,math=m)
    for rt in ('ridge','turn','walk','high'):
        yield 'local',config(rt,local=True)
    for s,k in P['cadences']:
        yield 'hold'+str(s)+str(k),config('ridge',cadence=s,offset=k)
if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4])
    with ProcessPoolExecutor(5) as pool:
        for record in pool.map(tryone,[(src,work,a,c)for a,c in trials()],chunksize=1):
            trial=record['trial'];rt=record['config']['route']
            dump(out/'screen'/(trial+'-'+rt+'.json.gz'),record)
            print(trial,rt,'bad',len(record['relapse']),'delta',record['maxError'],'over',record['total']['discarded'],
                 [round(r[1],4) if r[1]!=None else None for r in record['views']],flush=True)
