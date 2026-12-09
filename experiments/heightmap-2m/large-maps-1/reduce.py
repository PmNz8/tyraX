"""Reduce per-update records without needing the master. All readers use column names."""
from bench import *
def tables(q):
    a=np.asarray(q['updates']).T
    return dict(zip(q['columns'],a))
def digest(raw,native=None):
    c=raw['config'];t=tables(raw);m=raw['memory']
    measured=budget(c['radius'],c['tri'],c['ram'],c['p'],CFG['io'][c['io']]['slots'])
    assert m==measured
    assert (t['usedBytes']==m['fixed']+t['resident']*m['slot']).all() and max(t['usedBytes'])<=m['full']<=c['ram']
    assert (t['triangles']==t['patches']*32+t['edgeTriangles']).all() and max(t['triangles'])<=c['tri']
    assert max(t['inFlight'])<=CFG['io'][c['io']]['slots']
    assert max(t['active'])<=m['cap'] and max(t['prepared'])<=4 and max(t['records'])<=m['maxRecords']
    assert max(t.get('collisionError',[0]))<=.0001
    assert (t['readySplits']<=t['requestedSplits']).all()
    if native:
        assert native['name']==ident(c) and len(native['updates'])==len(raw['updates'])
        t.update(tables(native))
        assert (t['active']*81==t['bitwiseY']).all()
    work={k:dict(**summary(x),total=float(x.sum()),frame=int(x.argmax())) for k,x in t.items()}
    sam=raw['samples']
    agg={k:sum(a[k] for a in sam) for k in ('hits','credit','near','native','missing','extra','incomplete','tooCoarse','badY','edgePoints')}
    assert agg['credit']/max(agg['hits'],1)==raw['score']
    agg.update(edgeMax=max(a['edgeMax'] for a in sam),below=max(a['below'] for a in sam),
        count=len(sam),empty=sum(a['hits']==0 for a in sam),error=raw['errors'],
        passed=sum(a['ratio'] is not None and a['ratio']>=.95 for a in sam))
    assert agg['edgeMax']<=CFG['numeric']['sharedEdgeMetres']
    # Preserve the worst locations for false sky and false ground and the longest observed deficit.
    for k in ('missing','extra','below','edgeMax','incomplete','badY'):
        a=max(sam,key=lambda a:a[k])
        agg[k+'Peak']=[a[k],a['frame']]
    start=None;worst=(-1,None,None)
    for a in sam:
        if a['ratio'] is not None and a['ratio']<.95:
            if start is None:start=a['frame']
            worst=max(worst,(a['frame']-start,start,a['frame']))
        else:start=None
    agg['deficitSpan']=worst
    return dict(config=c,frames=len(raw['updates']),memory=m,**{k:raw[k] for k in ('tail','seconds','events','score','processPeak')},
        quality=agg,work=work,cppPeak=native['processPeak'] if native else None)
def totals(items):
    items=list(items)
    def total(k):return int(sum(q['work'].get(k,{}).get('total',0) for q in items))
    return dict(cases=len(items),updates=sum(q['frames'] for q in items),
        views=sum(q['quality']['count']for q in items),points=sum(int(q['quality']['edgePoints'])for q in items),
        rays=sum(q['quality']['count']*48**2 for q in items),maxEdge=max(q['quality']['edgeMax']for q in items),
        peakWorkingSet=max(q['processPeak'] for q in items),seconds=sum(q['seconds']for q in items),
        replayWorkingSet=max(q['cppPeak'] or 0 for q in items),
        comparisons=total('bitwiseY'),hostNs=total('hostNs'),cppNs=total('cppNs'),nativeOnly=sum(q['frames'] for q in items if q['cppPeak']),
        maxCollision=max(q['work'].get('collisionError',{}).get('max',0) for q in items),
        **{k:total(k) for k in ('reads','bytes','prepared','lookups','lateDrops','evicted','reloaded','collisionWait','triangles','records','surfaces','cppProbes')})
def collect(out):
    cases={ident(c):c for name in ('screen','probe','full','distance','guard') for c in read(out/(name+'.json'))}
    assert set(f.name[:-8] for f in (out/'raw').glob('*.json.gz'))==cases.keys()
    results={}
    for k,c in sorted(cases.items()):
        raw=read(out/'raw'/(k+'.json.gz'))
        native=read(out/'native'/(k+'.json.gz')) if c['strategy'] in ('view','axis') else None
        assert raw['config']==c
        results[k]=digest(raw,native)
    dump(out/'metrics.json.gz',results)
    overall=totals(results.values())
    dump(out/'totals.json',overall)
    print(overall)
    ledgers=[dict(radius=r,tri=tri,ram=b,p=p,io=io,**budget(r,tri,b,p,profile['slots'])) for r in CFG['radiiMetres']
        for tri in TRI for b in RAM for p in (32,64) for io,profile in CFG['io'].items()]
    dump(out/'budgets.json.gz',ledgers)
    return results
def num(q,key,stat='max'):
    return q['work'].get(key,{}).get(stat,0)
def fmt(a):return '—' if a==None else f'{100*a:.1f}'
def gen(out,results):
    lines=['# PC terrain measurements','',
      'Each case name identifies the route, policy and page size, medium, world side in metres, radius in metres, triangle ceiling and RAM limit in bytes. Values are measured on the host or modelled according to the [method](../METHOD.md). Follow the case links for compressed JSON. [All distributions](metrics.json.gz) include mean, median, P95, P99, maximum with update number and sum. The [RAM sweep](budgets.json.gz) also lists rejected combinations. Windows are sampled more densely at events.','',
      '## Visible detail and costs','',
      'Credit is a percentage of all sampled first source hits. Near is the percentage within 32 m that also passed. Time is microseconds per update on the host. Py includes scheduling, page handling and geometry accounting. C++ is cut, publication and topology only. Peak bytes charge fixed pools plus occupied page slots. Full includes every allocated slot. I/O excludes the separately charged base.','',
      '|Case|Credit %|Near %|Peak triangles|Peak records|Peak B|Full B|Reads|Transfer B|Py mean µs|C++ mean µs|',
      '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k,q in results.items():
        a=q['quality']
        near=fmt(a['native']/a['near'] if a['near'] else None)
        cpp=f"{num(q,'cppNs','mean')/1000:.2f}" if q['cppPeak'] else '—'
        lines.append(f"|[{k}](raw/{k}.json.gz)|{fmt(q['score'])}|{near}|{num(q,'triangles'):.0f}|{num(q,'records'):.0f}|{num(q,'usedBytes'):.0f}|{q['memory']['full']}|{num(q,'reads','total'):.0f}|{num(q,'bytes','total'):.0f}|{num(q,'hostNs','mean')/1000:.1f}|{cpp}|")
    lines+=['','## Error by case','','Source hits without a drawn hit and drawn ground over source sky are counts. Absolute errors use P95 / P99 / maximum. Locations use frame @ column,row in the 48² view, or frame @ column for skyline. Vertical and depth maxima include source-world XZ in metrics.json.gz.','',
            '|Case|Miss|Extra|Vertical m|At|Ray m|At|Sky px|At|','|---|---:|---:|---|---|---|---|---|---|']
    for k,q in results.items():
        a=q['quality']
        row=f"|{k}|{a['missing']}|{a['extra']}|"
        for label in ('vertical','depth','sky'):
            x=a['error'][label];pix=x['pixel'];loc=str(pix) if label=='sky' else f'{pix%48},{pix//48}'
            row+=" / ".join(f"{x[b]:.3f}"for b in ('p95','p99','max'))+f"|{x['frame']} @ {loc}|"
        lines.append(row)
    lines+=['','## Event delays','','Values after each event show credit at +30 and at the final observation in percent, then the first passing observation and the first passing observation sustained to the end of the event in updates. A dash means no sample at the deadline, no hits or no observed pass. Full first-to-last intervals and censoring are stored with each event. No interpolation between observations.','',
            '|Case|Event, update|+30 %|Last %|First|Through end|','|---|---|---:|---:|---:|---:|']
    for k,q in results.items():
        for e in q['events']:
            val=lambda key:'—' if e[key] is None else str(e[key])
            lines.append(f"|{k}|{e['name']} {e['frame']}|{fmt(e['at30'])}|{fmt(e['last'])}|{val('first')}|{val('throughEnd')}|")
    (out/'TABLES.md').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':
    out=Path(sys.argv[1]);gen(out,collect(out))
