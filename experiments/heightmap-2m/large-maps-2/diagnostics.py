"""Causal pairs, deadline failures, actual wait shares and peak neighbourhoods."""
from tables import *
def write(out,allcases):
    m=lambda c:allcases[name(c)]
    rows=[]
    for s in MODES:
        for period in (SUITE[:5],SUITE[5:]):
            rr=[m(spec(s,rt))for rt in period]
            assert all(r['dense']for r in rr)
            e=[q for r in rr for q in r['events']]
            a=sum(v['data30']>=.95 for v in e)
            rows.append([s,'regular' if len(period)>1 else 'high',len(e),a,
               sum(v['credit']!=None and v['credit']<=30 for v in e),passed(e),
               sum(v['through']!=None and v['through']<=30 for v in e),
               sum(v['data30']>=.95 and v['at30']<.95 for v in e),len(e)-a])
    doc=['# Additional diagnostics','','First counts a crossing on or before +30. At30 is the exact deadline. Held requires every remaining update through the end of the event. DataLate and LateWithData partition missed deadlines.','']
    doc+=table(rows,'Cut Set Events Data30 First At30 Held LateWithData DataLate'.split())
    rows=[]
    for l in STUDY['ladder']:
        for io in ('disc','ideal'):
            for serial in (True,False):
                r=m(case('cone',units=144,ladder=l,serial=serial,io=io));w=r['work']
                rows.append([l,io,'serial'if serial else 'overlap',pct(r['score']),pct(r['events'][0]['at30']),
                    *[int(w[f]['max'])for f in ('blendVertices','triangles','newSamples')],int(w['reads']['sum']),round(w['motion']['max'],3)])
    doc+=['## Publication and spacing','','Same 144-unit cone, eight steps, 972 input samples. A causal screen only.','']+table(rows,'Ladder IO Policy Passing Cold30 GridPeak TriPeak InputPeak Reads Δm'.split())
    rows=[]
    for rt in ('turn','ridge','start'):
        for l in STUDY['ladder']:
            r=m(finalist('belt',rt,ladder=l));w=r['work']
            rows.append([rt,l,pct(r['score']),passed(r['events']),*[int(w[k][stat]) for k,stat in
                [('reads','sum'),('bytes','sum'),('prepared','sum'),('newSamples','sum'),('blendVertices','sum'),('surfaceBytes','sum'),('boundBytes','sum'),('records','sum'),('triangles','max')]]])
    doc+=['## Matched spacing on belt','']+table(rows,'Route Ladder Passing Pass30 Reads Bytes Prep Inputs GridVertices GridB BoundsB Records PeakTri'.split())
    rows=[]
    for s in ('hull','belt'):
        for io in ('disc','slow'):
            for pre,pair in ((0,False),(1,False),(0,True),(1,True)):
                r=m(case(s,io=io,units=192,steps=16,pre=pre,group=pair));w=r['work']
                rows.append([s,io,pre,int(pair),pct(r['score']),int(w['reads']['sum']),int(w['bytes']['sum']),
                    int(w.get('waste',{}).get('sum',0))+r['tail']['unused'],int(w['nodeTests']['sum'])])
    doc+=['## Prediction and paired reads on turn','','Pre is the forward interval in seconds for a complete forecast cut. Loss includes stale, wasted and unused resident bytes. Outstanding jobs remain separate.','']+table(rows,'Cut IO Pre Pair Passing Reads Bytes Loss Tests'.split())
    rows=[]
    for c in group('track'):
        for mode in ('ordinary','stationary','motion'):
            a=c.copy()
            if mode=='ordinary':del a['foot']
            if mode=='stationary':a['foot']=True
            r=m(a);w=r['work']
            z=counts(read(out/'raw'/(name(a)+'.json.gz')))['collisionWait']
            first=int(z.argmin())
            rows.append([c['route'],c['strategy'],mode,first,int(z[first:].sum()),passed(r['events']),pct(r['score']),int(w['reads']['sum']),int(w['bytes']['sum'])])
    doc+=['## Collision request sensitivity','','First is the first update with a native collision. Gaps counts unavailable collision updates after that first success. Stationary reserves the boundary neighbourhood even at rest. Motion only requests it on measured sub-guard movement. Both predict the native page 0.4 seconds ahead at speed.','']+table(rows,'Route Cut Policy First Gaps Pass30 Passing Reads Bytes'.split())
    keys='continuity oldCut support work transfer queue noPage fence'.split()
    rows=[]
    for rt in ('turn','ridge','pressure','long','exchange','stress'):
        for s in MODES:
            c=spec(s,rt)
            if name(c) not in allcases:continue
            r=m(c);w=r['work'];L=r['lag']['dataNative']
            rows.append([rt,s,*[pct(r['waitShare'].get('wait_'+k,0))for k in keys],L['n'],L['unobserved'],round(L.get('p95',0),2)])
    doc+=['## Split time attribution','','Shares count split-updates. The last three columns refer to durations between data availability and a full interior phase in one continuous demand. Open or cancelled observations have no invented completion time.','']+table(rows,['Route','Cut',*keys,'Observed','Censored','P95'])
    rows=[]
    for rt in ('pressure','stress','long','turn'):
        for s in MODES:
            c=spec(s,rt);r=m(c);a=counts(read(out/'raw'/(name(c)+'.json.gz')))
            # A nonempty physical queue with spare staging exits service only on failed replacement.
            n=len(a['queued']);zero=np.zeros(n);stalled=(a['queued']>0)&(a['inFlight']<CFG['io'][c['io']]['slots'])
            wait=a.get('wait_queue',zero)
            assert (a.get('victimTests',zero)[stalled]>0).all()
            rows.append([rt,s,int(stalled.sum()),int(wait[stalled].sum()),int(wait[~stalled].sum()),
                         *[int(a.get(k,zero).sum())for k in ('wait_noPage','wait_fence','refused','lateDrops','evicted','reloaded')]])
    doc+=['## Back pressure inside Queue','','Stall is updates with queued work and a free transfer slot but no eligible cache victim. NoVictim and Channel split the Queue column above in split-updates. AllPinned and Fence are separate split causes, followed by physical record counts. A needed higher-priority page may prevent replacement even when it has no grid pin.','']+table(rows,'Route Cut Stall NoVictim Channel AllPinned Fence Refused Late Evict Reload'.split())
    rows=[]
    for s in MODES:
        a=counts(read(out/'raw'/(name(spec(s))+'.json.gz')))
        for peak in ('blendVertices','triangles'):
            mid=int(a[peak].argmax())
            for i in range(max(mid-2,0),min(mid+3,len(a[peak]))):
                values=[int(a[k][i])if k in a else '—'for k in ('prepared','surfaces','blendVertices','surfaceBytes','boundBytes','triangles','records','packBytes','packNs')]
                rows.append([s,peak,i,*values])
    doc+=['## Five updates around each turn peak','']+table(rows,'Cut Peak Frame New Refresh Vertices GridB BoundsB Tri Records OutputB NativePackNs'.split())
    rows=[]
    for s in MODES:
        for rt in SUITE+['start','pressure','valley']:
            c=spec(s,rt);r=m(c);p=r['packed'];v=read(out/'dense'/(name(c)+'.json.gz'))['samples']
            first=r['firstSafe']
            rows.append([rt,s,first,sum(not q['admit']for q in v[first:]),sum(not q['collision']for q in v[first:]),
                    r['below'],round(min(q['eyeClear'] for q in v),3),p.get('rays','—'),p.get('missing','—'),p.get('extra','—'),p.get('over','—'),round(p['maxDepth']*1000,5)if p else '—'])
    doc+=['## Per-update validation','','Relapses and ColGap start with the first safe observation. Below and minimum clearance include startup. The final five fields compare submitted triangles against the displayed grid, separately from master quality. Over counts depth differences greater than 0.1 mm.','']+table(rows,'Route Cut Safe Relapses ColGap Below MinClear_m Rays Missing Extra Over Max_mm'.split())
    (out/'DIAGNOSTICS.md').write_text('\n'.join(doc).rstrip()+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':
    dest=Path(sys.argv[1]);write(dest,read(dest/'metrics.json.gz'))
