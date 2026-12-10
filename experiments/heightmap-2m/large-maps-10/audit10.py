"""Reconcile service against its disjoint subintervals, cadence, holds and drive ownership."""
from lab10 import *
from metrics7 import PHASE,loadz,savez,origin,Counter
import review9 as prev
from statistics import mean
SPLIT='align terrainRelease modelRelease'.split()
JOB=PHASE[:11]+SPLIT+['actorTicks','objectTicks','modelSend']
def digest(rows,limit):
    if not rows:return None
    raw='i k tri new n changed pressure kept seq issued inflight terrainBags objectBags busyAfter submitted actors decor materials reused rebuilt busy start done evicted bytes reason resident'.split()
    def entry(r):
        return {k:r.get(k)for k in raw}|{k:round(r[k]/MS,6)for k in times}|dict(atMs=r['ms'])
    split='align'in rows[0]
    items=JOB if split else PHASE[:12]+['actorTicks','objectTicks','modelSend']
    times=items+['dispatch','service','end','whole','interval']
    if split and rows[0]['request']:times+=['clear','request','finishWait']
    cap=GAME if rows[0]['parts']else 10.
    for r in rows:
        r['dispatch']=r['service']-sum(r[k]for k in items)
        assert r['dispatch']>=0 and r['whole']==r['service']+r['end']
        assert r['actors']==568*(r['parts']&1)==568*r['animTicks']
        assert (r['parts']&1)or not r['actorTicks']
        assert (r['parts']&2)or not (r['objectTicks']or r['submitted']or r['nearby']or r['decor'])
        assert r['submitted']==min(limit,r['candidates'])<=r['nearby']
        assert r['materials']==1+bool(r['actors'])+bool(r['submitted'])
        if split and r['rebuilt']+r['reused']:assert r['rebuilt']+r['reused']==r['submitted']
        r['sumTri']=r['tri']+r['actors']+r['decor']
    def stats(k):
        a=[r[k]for r in rows]
        return dict(min=min(a),mean=mean(a),max=max(a))
    elapsed=sum(r['interval']for r in rows)/MS
    holds=[r for r in rows if r['reason'] and r['asked']]
    worst=max(range(len(rows)),key=lambda i:rows[i]['service'])
    # k=0 starts at loop entry. It has a ready time but no preceding flip.
    # Keep it in exposure and explicitly exclude it from inter-flip statistics.
    intervals=[r['interval']/MS for r in rows if r['k']>0]
    graph={k:distribution(intervals if k=='interval'else [r[k]/MS for r in rows],
         cap if k=='service' else 1.5*GAME if k=='interval' else math.inf)for k in times}
    return dict(limit=cap,stats=graph,lost=sum(max(0,round(ms/GAME)-1)for ms in intervals),
        firstWindowMs=rows[0]['interval']/MS if rows[0]['k']==0 else None,
        work={k:stats(k)for k in 'tri sumTri n new actors decor nearby candidates submitted materials bytesGS heap reused rebuilt retained seq inflight'.split()if k in rows[0]},
        anim=sum(r['animTicks']for r in rows),asked=sum(r['asked']for r in rows),moved=sum(r['moved']for r in rows),
        mps=1000*sum(r['moved']for r in rows)/elapsed,flipsMs=elapsed,holds=len(holds),holdMs=sum(r['dt']*1000 for r in holds),
        causes=dict(Counter(r['reason']for r in holds)),worst=entry(rows[worst]))
def edges(rows,cap):
    # All late steps and all >2ms fences, plus their predecessors, successor and the peak.
    wanted={i for i,r in enumerate(rows)if r['service']>cap*MS or r['finish']>2*MS or r['interval']>1.5*GAME*MS}
    wanted.add(max(range(len(rows)),key=lambda i:rows[i]['service']))
    indexes=sorted({j for i in wanted for j in range(max(0,i-3),min(i+2,len(rows)))})
    return dict(events=[rows[i]['i']for i in sorted(wanted)],ticksPerMs=MS,
        context=[{k:v for k,v in rows[i].items()if k not in ['want','plan','active'] and (not isinstance(v,float)or math.isfinite(v))}for i in indexes])
def build(arm):
    path=W/'builds'/arm/'build.json'
    return load(path if path.is_file()else R/arm/'build.json')
def trial(arm,name):
    folder=R/arm/name;out=R/'audit'/arm/(name+'.json');raw=sha(folder/'H6.bin.gz')
    if out.exists():
        a=load(out);assert a['raw']==raw
        if 'firstWindowMs'in a['play']:return a
    m,tail,allrows=read(folder)
    if not allrows:return
    info=load(folder/'run.json');config=info['config'].split();s=summary(folder);b=build(arm)
    assert b['elf']==info['elf']
    g=allrows[m['prepare']:];limit=b.get('objects',16)
    a=prev.audit7.audit(SRC,arm,name)
    decisions,tot=prev.audit8.refusals(allrows,16179)
    if m['route']not in (17,18):
        prev.audit8.retries(arm,name)
        if name.startswith(('diagonal','start','fault','pressure','blind','reserve')):savez(R/'denials'/arm/(name+'.json.gz'),decisions)
    else:
        assert len(g)<int(config[3]) and abs(s['moved']-6464)<1e-5
        a['drive']=prev.mediaStats(allrows)
        assert a['pages']>51 and a['drive']['differentReread']>0 and s['evicts']>0 and not a['drive']['pending']
    mode='capture'if int(config[9])else 'witness' if m['check'] else 'timed'
    a.update(mode=mode,raw=raw,prepared=m['prepare'],hostSeconds=info['wallSeconds'],denials=tot,
        logMs=s['recordCycles']/MS/len(allrows),mainToFirstMs=allrows[0].get('firstFlip',0)/MS or None,
        warmup=digest(allrows[:m['prepare']],limit),play=digest(g,limit),eyeFloor=min(r['eye']-r['visible']for r in allrows))
    if m['check']and g[0]['actors']:a['animation']=prev.poses(allrows)
    if (folder/'host.json').is_file():
        rec=load(folder/'host.json')
        a['hostCpuMean']=mean(rec['systemCpuPct'])if rec['systemCpuPct']else None
        a['hostStart']=rec['start'];a['hostEnd']=rec['finish']
    if mode=='timed':savez(R/'tails'/arm/(name+'.json.gz'),edges(allrows,a['play']['limit']))
    save(out,a);return a
def pooled(arm,names):
    values=[trial(arm,name)for name in names]
    assert all(x['mode']=='timed'for x in values)
    g=[]
    for name in names:
        m,t,rows=read(R/arm/name)
        g.extend(rows[m['prepare']:])
    a=digest(g,build(arm).get('objects',16))
    for k,item in a['stats'].items():item['streak']=max(x['play']['stats'][k]['streak']for x in values)
    for k in ['hostCpuMean','logMs']:a[k]=mean(x[k]for x in values)
    a['runs']=names
    return a
if __name__=='__main__':
    for arm in sys.argv[1:]:
        for f in sorted((R/arm).glob('*/summary.json')):
            if (f.parent/'run.json').exists():trial(arm,f.parent.name)
