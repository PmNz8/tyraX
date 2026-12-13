"""Receipt-driven time, pressure and presentation roll-up. No exclusions in absolute rows."""
import io,csv,gzip,collections
import numpy as np
from paths18 import *
import campaign18 as runs
import cost17 as prior,aligned17
from measure18 import EXTENDED,CYCLES
from cost17 import sc,aggregate,route,at,GAME
OUT=RESULTS/'tables18'
def cases(mode,with_rim=True):
    yield from runs.plan(mode)
    if with_rim and tuple(mode)==runs.TIMED:
        import rim18,canopy18
        rim18.configure()
        yield from rim18.jobs()
        canopy18.configure()
        yield from canopy18.jobs()

def csvfile(name,rows,dst=OUT):
    if not rows:return
    fields=dict.fromkeys(k for r in rows for k in r)
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames=list(fields),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    write(dst/(name+'.csv'),f.getvalue())

def visible(x):return x[:,1]==2
def quant(d):
    if not len(d):return {}
    return dict(mean=float(d.mean()),p95=float(np.quantile(d,.95)),p99=float(np.quantile(d,.99)),peak=float(d.max()))

def scenery(log):
    if not len(log):return {}
    mesh=(log['leafV'].astype('i')+log['stoneV'])//3
    # The old cardV counter includes direct herb attempts rejected by
    # quad's screen test. Use the actual packet cursor for output counts.
    crossed=3*mesh-log['meshV'].astype('i')
    assert (crossed>=0).all() and not (crossed%12).any()
    extra=log['cardV'].astype('i')-2*log['gif']-crossed
    assert (extra>=0).all() and not (extra%2).any()
    culled=extra//2
    assert (culled+crossed//12<=log['herbs']).all()
    values={name:log[name]for name in 'blocks examined tree1 rock1 ground lod0 lod1 lod2 near mid far herbs peaks bags tree rock leafV stoneV held gif'.split()}
    values.update(spatialTris=mesh,objectTris=log['meshV']//3,extraHerbTris=crossed//3,
                 rejectedHerbs=culled,sentHerbs=log['herbs']-culled,
                 prepare=log['project']/CYCLES,sendFences=log['submit']/CYCLES,
                 direct=(log['project'].astype(float)+log['submit'])/CYCLES)
    values.update({k:np.sqrt(log[k]) for k in ('farTree','farRock','farPeak')})
    return dict(n=len(log),overflow=int(log['overflow'].sum()),**{k:quant(v) for k,v in values.items()})

def names(g,l):
    full=l.endswith('_3')
    if not full:
        yield 'terrain'
        if g=='split':yield 'extraTerrain'
        else:yield 'legacyTerrain'
    else:
        yield 'full'
        yield 'group-'+g
        if g in runs.MAIN:yield 'main'
        if g in ('world','short','dvd') and not l.startswith('nw-'):yield 'historicalRepresentatives'
        if g in ('world','short','dvd','biomes') and not l.startswith('nw-'):yield 'representative'
        if route(l) not in ('pressure','relocate','fault','reserve'):yield 'normal'
        if g in ('short','dvd') and l.startswith('speed'):yield 'atSpeed'
        if g in ('biomes','load','rim','canopy'):yield 'added'
        if g in ('load','rim','canopy'):yield 'loaded'
    yield 'case-'+route(l)+'-'+l[-1]

def loadnew(a,l,x):
    raw=gzip.decompress((RESULTS/a/l/'H18.bin.gz').read_bytes())
    data=np.frombuffer(raw,EXTENDED)
    assert len(data)==len(x)
    return data

def details(a,l,x):
    d=loadnew(a,l,x)
    if l.endswith('_0'):
        assert not any(d.tobytes())
        return
    take=visible(x)
    return d[take]

def timing(partial=False,with_rim=True):
    output=OUT if not partial else RESULTS/'preview18'
    summary={};amounts=collections.defaultdict(list);logs=collections.defaultdict(list)
    populations=[];evidence=[];pairs=[];incident=[];perroute=[];effects={}
    reached=collections.defaultdict(list)
    def enter(name,side,x):
        if len(x):amounts[name,side].append(x)
    jobs=list(cases(runs.TIMED,with_rim))
    for g,a,l in jobs:
        path=prior.OUT/'steps'/a/(l+'.json')
        if not path.exists():
            if not partial:raise FileNotFoundError(path)
            continue
        r=doc(path)
        key=a+'/'+l
        source=doc(RESULTS/a/l/'run.json')
        assert r['trace']==sha(RESULTS/a/l/'H6.bin.gz')
        assert r['disc']==source['disc'] and r['elf']==source['elf']
        assert not r['reduced'] and not r['dropped']
        side='C17c' if a in runs.CONTROLS else 'H18'
        base=dict(group=g,edition=side,arm=a,test=l,parts=r['parts'])
        x,ids=at(a,l)
        v=visible(x)
        masks={'all':np.ones(len(x),bool),'preroll':x[:,1]==0,'panel':x[:,1]==1,
               'visible':v,'play':x[:,2]==1,'moving':v&(x[:,sc('moved')]>0)}
        for name,mask in masks.items():
            if mask.any():populations.append(dict(**base,pop=name,**aggregate(x[mask])))
        if g in runs.MAIN and r['parts']==3:
            for name in ('preroll','panel','moving','all'):
                enter('main-'+name,side,x[masks[name]])
            enter('main-pressure',side,x[v&(x[:,sc('pressure')]>0)])
        for n in names(g,l):enter(n,side,x[(x[:,2]==1) if n.startswith('case-') else v])
        evidence.append({**base,**r})
        ee=doc(path.with_suffix('.incidents.json'))
        assert r['countEvents']==len(ee)
        if side=='H18':
            d=loadnew(a,l,x)
            if r['parts']==0:assert not any(d.tobytes())
            else:
                log=d[v]
                detail=scenery(log)
                effects[key]=detail
                for n in names(g,l):
                    if not n.startswith('case-'):logs[n].append(log)
                presence=x[:,sc('submitted')]>0
                wood=d['tree1']>=50
                under=x[:,sc('pressure')]>0
                labels={'housesAndTrees':v&presence&wood,
                        'loadedHousesAndTrees':v&presence&wood&(x[:,sc('tri')]>=6400),
                        'limitHousesAndTrees':v&presence&wood&under&(x[:,sc('tri')]>=6400),
                        'pressureNatural':v&under&(x[:,sc('tri')]>=6400),
                        'vegDraw':v&(d['gif']>0)}
                for n,mask in labels.items():
                    enter(n,side,x[mask]);logs[n].append(d[mask])
                    if mask.any():
                        w=x[mask]
                        t=int(w[w[:,sc('service')].argmax(),0])
                        reached[n].append(dict(**base,n=len(w),k=t,atMax=dict(nearTrees=int(d[t]['tree1']),
                                    buildings=int(x[t,sc('submitted')]),triangles=int(x[t,sc('tri')]),
                                    service=float(x[t,sc('service')]))))
                if len(log):
                    assert not detail['overflow'],key
                    perroute.append(dict(**base,n=len(log),**{
                        k+f.title():v[f]for k,v in detail.items()if isinstance(v,dict)for f in v}))
            for v0 in ee:
                z=d[v0['k']]
                v0.update(layerPrepare=float(z['project'])/CYCLES,layerSendFences=float(z['submit'])/CYCLES,
                          vegetation=int(z['tree1']),leafVertices=int(z['leafV']),stoneVertices=int(z['stoneV']),sprites=int(z['gif']))
        incident.extend({**base,**e}for e in ee)
    records={(r['arm'],r['test']):r for r in evidence}
    for g,b,l in jobs:
        a=runs.PAIRS.get(b)
        if not a or (a,l)not in records or(b,l)not in records:continue
        for field in ('config','profile','application','firmware'):
            assert records[a,l][field]==records[b,l][field],(a,b,l,field)
        u,x,y=prior.price(g,a,l,b)
        aligned=aligned17.offsets(a,b,l)
        if aligned is not None:
            v,w,exact,close,more=aligned
            u.update({'aligned_'+k:t for k,t in more.items()})
            if exact.any():
                for n in names(g,l):
                    if n.startswith('case-')or n in ('main','full','representative','terrain','added','normal','atSpeed'):
                        enter(n+'-aligned','C17c',v[exact]);enter(n+'-aligned','H18',w[exact])
        pairs.append(u)
        if x is None:continue
        for n in names(g,l):
            enter(n+'-paired','C17c',x);enter(n+'-paired','H18',y)
    for (name,side),lst in amounts.items():
        z=np.concatenate(lst)
        summary.setdefault(name,{})[side]=aggregate(z)
    for k,v in summary.items():
        if 'C17c'in v and 'H18'in v:
            a,b=v['C17c'],v['H18']
            v['delta']={f:b[f]-a[f]for f in a}
            if k.endswith(('-paired','-aligned')):
                u,w=[np.concatenate([x[:,sc('service')]for x in amounts[k,s]])for s in ('C17c','H18')]
                v['differences']=quant(w-u)
    items={k:scenery(np.concatenate(v))for k,v in logs.items()}
    for k,v in [('time',summary),('cases',effects),('cover',items),('combinations',reached)]:
        if not partial:save(output/(k+'.json'),v)
    if not partial:
        for name,data in [('all',populations),('bursts',incident),('pairs',pairs),('coverage',perroute),('receipts',evidence)]:
            csvfile(name,data,output)
        save(output/'columns.json',dict(steps=prior.KEYS,keys=['camera','rider','active with cap','request','buildings and LODs']))
    print('Traces',len(records),'pairs',len(pairs),'incidents',len(incident))
    return summary,items

def print_rows(table):
    for name in ('case-speed20-3','case-speed40-3','case-dense-3','representative-paired','main','main-paired',
                 'main-aligned','full','terrain','group-load','group-rim','limitHousesAndTrees','loadedHousesAndTrees'):
        for side in ('C17c','H18'):
            if side in table.get(name,{}):
                v=table[name][side]
                print(name,side,*(round(v[k],4)for k in ('n','mean','p95','p99','peak','late','lost','over10')))
if __name__=='__main__':print_rows(timing('--partial'in sys.argv,'--no-rim'not in sys.argv)[0])
