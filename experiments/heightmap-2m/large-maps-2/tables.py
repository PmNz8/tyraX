"""Reduce archived evidence without the master, page image or native tools."""
from common import *
from schedule import finalist
from run import group
import collections
LABELS='diagnosis controls screen focus guard qualification trade descent collision track'.split()
SUITE='turn ridge lap long walk high'.split()
MODES='view axis hull belt'.split()
EXTRA='start valley flat exposure orient jitter pressure exchange descent edge stress'.split()
def spec(s,rt='turn',**args):
    if rt=='stress':args.setdefault('io','slow')
    return (case if s in MODES[:2] else finalist)(s,rt,**args)
def pct(v):return '—' if v is None else '%.2f%%'%(v*100)
def num(x):return '—' if x is None else str(x)
def passed(ev):return sum((a['at30'] or 0)>=.95 for a in ev)
def counts(f):
    a=np.array(f['updates'],dtype='f8')
    return dict(zip(f['columns'],a.T))
def reduce_case(out,c):
    key=name(c);record=read(out/'raw'/(key+'.json.gz'))
    assert record['config']==c
    arr=counts(record);mem=record['memory']
    assert arr['triangles'].max()<=c['tri'] and arr['usedBytes'].max()<=mem['full']<=c['ram']
    dense=out/'dense'/(key+'.json.gz')
    ev=record['events'];views=record['samples']
    assert all(v['edgeMax']<=.001 and v['credit']<=v['history'] for v in views)
    extra=None
    if dense.exists():
        extra=read(dense)
        assert len(extra['samples'])==len(record['updates'])
        for q in views:
            a=extra['samples'][q['frame']]
            for field in ('credit','data','missing','extra','badY','native','hits','ratio','admit'):
                assert a[field]==q[field],(key,field)
        ev=extra['events']
    work={}
    for k,data in arr.items():
        w=work[k]=summary(data)
        w.update(sum=float(data.sum()),frame=int(data.argmax()))
    waits={k:v['sum'] for k,v in work.items() if k.startswith('wait_')}
    total=sum(waits.values())
    sums={k:sum(v[k]for v in views)for k in 'hits history credit data near native missing extra tooCoarse missingData incomplete delay badY edgePoints'.split()}
    q=extra['samples'] if extra else views
    timing={}
    for start,finish,description in [(1,2,'requestData'),(2,3,'dataPrep'),(3,4,'prepFinish'),(4,5,'finishNative'),(2,5,'dataNative')]:
        delta=[row[finish]-row[start] for row in record['lifetimes'] if row[start]>=0 and row[finish]>=row[start]]
        timing[description]=dict(summary(delta),unobserved=len(record['lifetimes'])-len(delta))
    boot={}
    if c['route']=='start':
        for k,admit in [('safe',lambda a:a['admit']),('visible',lambda a:a['admit'] and a['ratio']>=.95)]:
            lastFail=max([a['frame'] for a in q if not admit(a)]+[-1])
            i=next((v['frame'] for v in q if v['frame']>lastFail),None)
            if i is None:boot[k]=None;continue
            t=record['tail']
            boot[k]=dict(frame=i,ms=(t['bootTicks']+i*STEP)/3000,base=t['bootBytes'],
                totalBytes=t['bootBytes']+int(arr['bytes'][:i+1].sum()),maxBytes=int(arr['usedBytes'][:i+1].max()),
                **{f:int(arr[f][:i+1].sum()) for f in ('reads','prepared','surfaceBytes','samples','records','packBytes','triangles')})
    pack=extra['packed'] if extra else []
    drift={}
    if pack:
        drift={k:sum(a[k] for a in pack) for k in ('rays','common','missing','extra','over')}
        drift.update(maxDepth=max(a['maxDepth']for a in pack),frame=int(np.argmax([a['maxDepth']for a in pack])))
    return dict(config=c,frames=len(record['updates']),observations=len(views),score=record['score'],legacy=sums['history']/max(1,sums['hits']),
        sampled=sums,errors=record['errors'],tail=record['tail'],edgeMax=max(a['edgeMax']for a in views),work=work,
        events=ev,dense=bool(extra),denseErrors=extra['errors'] if extra else None,gate=boot,lag=timing,packed=drift,
        below=sum(v['below']>0 for v in q),admitMiss=sum(not v['admit'] for v in q),admitChecks=len(q),
        firstSafe=next((v['frame']for v in q if v['admit']),None),skyMotion=max(a.get('skyMotion',0)for a in q),
        processPeak=record['processPeak'],memory=mem,waitShare={k:v/total for k,v in waits.items()} if total else {})
def table(rows,header):
    return ['| '+' | '.join(header)+' |','|'+'|'.join(['---']*len(header))+'|',
            *['| '+' | '.join(map(str,row))+' |' for row in rows],'']
def report(out,allcases):
    m=lambda c:allcases[name(c)]
    def val(r,k,a='max'):return r['work'].get(k,{}).get(a,0)
    def total(r,k):return int(val(r,k,'sum'))
    def peak(r,k):return int(val(r,k))
    def compact(c):
        r=m(c);w=r['work'];a=r['sampled'];t=r['events'];den=a['hits']
        return [c['route'],c['strategy'],pct(r['score']),f'{passed(t)}/{len(t)}',pct(a['data']/den) if den else '—',
            pct(a['native']/a['near']) if a['near'] else '—',peak(r,'triangles'),peak(r,'storedTriangles'),
            total(r,'reads'),total(r,'evicted'),total(r,'reloaded'),round(val(r,'motion'),2),f"{r['admitMiss']}/{r['admitChecks']}"]
    def compactHeader():return 'Route Cut Passing Deadlines Data Near2m Sent Kept Reads Evict Reload Δm GateMiss'.split()
    outmd=['# Qualification tables','',
           'Passing and data use the historical sampling cadence and the reference hit denominator. Near2m includes the height test. Deadlines are the +30 observations. High is the historical rapid climb and descent stress. GateMiss counts unsafe updates where dense logs exist and sampled views elsewhere. Δm is peak retained-grid movement including hidden grids. Kept includes seam geometry before clipping.','']
    score=[]
    for s,b in [('view',0),('axis',0),('hull',0),('belt',0),('view',2),('axis',2)]:
        rr=[m(spec(s,rt,b=b)) for rt in SUITE]
        events=lambda rr:[a for r in rr for a in r['events']]
        def stat(rr):
            e=events(rr)
            return f'{passed(e)}/{len(e)}'
        score.append([s,rr[0]['config']['ram'],rr[0]['config']['tri'],stat(rr[:-1]),stat(rr[-1:]),stat(rr),
            max(peak(r,'triangles')for r in rr),max(peak(r,'usedBytes')for r in rr),max(r['memory']['full']for r in rr)])
    outmd+=table(score,'Cut LimitB Cap Regular High Historical PeakTri PeakB ReservedB'.split())
    outmd+=['## Matched routes','']+table([compact(spec(s,rt))for rt in SUITE for s in MODES],compactHeader())
    outmd+=['## Additional scenarios','']+table([compact(spec(s,rt)) for rt in EXTRA for s in MODES if name(spec(s,rt)) in allcases],compactHeader())
    outmd+=['## Controlled changes','']
    rows=[]
    for rt in ('turn','ridge'):
        for s in MODES[2:]:
            for c in [spec(s,rt),*[a for a in group('trade') if a['strategy']==s and a['route']==rt]]:
                r=m(c)
                rows.append([rt,s,c['ladder'],c['ram'],c['tri'],c['units'],c['work'],r['memory']['pages'],
                    pct(r['score']),passed(r['events']),peak(r,'triangles'),total(r,'reads'),peak(r,'newSamples'),
                    peak(r,'blendVertices'),total(r,'surfaceBytes'),round(val(r,'motion'),2)])
    outmd+=table(rows,'Route Cut Ladder RAM Tri Units Input Pages Passing Pass30 PeakTri Reads NewPeak BlendPeak GridB Δm'.split())
    rows=[]
    for s in ('view','hull','belt'):
        for c in [*[spec(s,'scale',r=512,size=u) for u in CFG['worldMetres']],
                  *[spec(s,r=r)for r in CFG['radiiMetres']],*[spec(s,io=io)for io in ('ideal','fast','slow')]]:
            r=m(c);rows.append([s,c['route'],c['world'],c['radius'],c['io'],pct(r['score']),passed(r['events']),
                total(r,'nodeTests'),total(r,'reads'),total(r,'bytes'),peak(r,'usedBytes'),peak(r,'triangles')])
    outmd+=['## Scale and I/O','']+table(rows,'Cut Route World Radius IO Passing Pass30 Tests Reads Bytes PeakB PeakTri'.split())
    rows=[]
    for s in MODES:
        r=m(spec(s,'start'))
        for gate,b in r['gate'].items():
            rows.append([s,gate,*([b['frame'],round(b['ms'],3),b['reads'],b['totalBytes'],b['maxBytes'],b['prepared'],b['samples'],b['surfaceBytes'],b['records']] if b else ['—']*9)])
    outmd+=['## Admission on the fixed spawn','',
        'Each frame is the first passing through the end. Visible also requires 95% credit. Totals include the admission update. Bytes includes base boot. Reads excludes that initial base read.','']+table(rows,'Cut Gate Frame ms Reads Bytes PeakB Prep Samples GridB Records'.split())
    rows=[]
    for s in MODES:
        r=m(spec(s))
        for k in ('nodeTests','supportTests','dependencyTests','lookups','newSamples','prepared','surfaces','retained','blendVertices','changedY','phaseReads','sourceReads','samples','surfaceBytes','boundBytes','storedTriangles','triangles','edgeTriangles','degenerates','records','packBytes','packets','usedBytes','bakeNs','packNs'):
            if k not in r['work']:continue
            w=r['work'][k]
            rows.append([s,k,*[round(w[k],2)for k in ('mean','p95','p99','max')],w['frame'],int(w['sum'])])
    outmd+=['## Turn work by update','','Missing native timings for the old model are unavailable. All columns and routes are in [metrics](metrics.json.gz).','']+table(rows,'Cut Counter Mean P95 P99 Max Update Sum'.split())
    rows=[]
    for rt in SUITE+EXTRA:
        for s in MODES:
            if name(spec(s,rt)) not in allcases:continue
            r=m(spec(s,rt));a=r['sampled']
            row=[rt,s,*[a[k]for k in ('missing','extra','tooCoarse','missingData','incomplete','badY')]]
            for k in ('vertical','depth','sky'):
                row+=[' / '.join('%.3f'%r['errors'][k][tag]for tag in ('p95','p99','max')) if r['errors'][k]['n'] else '—']
            rows.append(row+[round(r['edgeMax']*1000,4)])
    outmd+=['## Independent diagnostics','','Counts can overlap. Triplets give P95 / P99 / maximum for each error. The raw and reduced logs include worst update, pixel and reference XZ for height and depth.','']+table(rows,'Route Cut Missing Extra Coarse DataMissing Unfinished BadY Y_m Depth_m Sky_px Edge_mm'.split())
    (out/'TABLES.md').write_text('\n'.join(outmd).rstrip()+'\n',encoding='utf8',newline='\n')
    events=['# Local reaction windows','','Times are offsets in updates. Empty means the threshold was not observed. All first hits and sustained times are exact at the update level on dense rows. Remaining rows use the frozen sampling schedule. A missing +30 may also indicate a shorter event or no reference hits. Lag is first passing minus first data, each at 95%. The last eight columns count split-updates from +0 through +30 inclusive or cancellation.','']
    for rt in SUITE+EXTRA:
        rows=[]
        for s in MODES:
            if name(spec(s,rt)) not in allcases:continue
            r=m(spec(s,rt))
            for e in r['events']:
                rows.append([s,'all' if r['dense'] else 'sample',e['label'],e['start'],*[num(e[k])for k in ('collision','data','built','settled','credit','through','lag')],pct(e['at30']),pct(e['last']),*e['waits'].values()])
        events+=['## '+rt,'']+table(rows,'Cut Rate Event Start Col Data Built Ready First Held Lag At30 Last IO Queue Fence Slot Old Support Work Morph'.split())
    (out/'EVENTS.md').write_text('\n'.join(events).rstrip()+'\n',encoding='utf8',newline='\n')
    print('\n'.join(outmd[:12]))
def reduce(out):
    configs={}
    for label in LABELS:
        cases=read(out/(label+'.json'))
        assert {name(c):c for c in group(label)}=={name(c):c for c in cases},label
        configs.update({name(c):c for c in cases})
    assert {p.name for p in (out/'raw').glob('*.json.gz')}=={k+'.json.gz'for k in configs}
    results={k:reduce_case(out,c) for k,c in configs.items()}
    dump(out/'metrics.json.gz',results)
    report(out,results)
    print(len(results),'cases',sum(r['frames']for r in results.values()),'updates',sum(r['observations']for r in results.values()),'views')
if __name__=='__main__':reduce(Path(sys.argv[1]))
