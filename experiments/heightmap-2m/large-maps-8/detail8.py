"""Preserve original observer decisions and track how long geometric recovery lasts."""
from timing8 import *
from metrics7 import groupby,origin,deps,bank
def ok(x,metric):return x['hits']>0 and 100*x[metric]>=95*x['hits']
def gaps(seq):
    return [[g[0],g[-1]] for good,items in groupby(range(len(seq)),lambda i:seq[i]) if not good for g in [list(items)]]
def cohort(arm,name):
    f=R/arm/name
    m,_,rows=read(f)
    data=loadz(R/'quality'/arm/(name+'.json.gz'))
    detail=loadz(R/'detail'/arm/(name+'.json.gz'))
    check=[v for v in data if 'maxY'in v]
    full=len(data)==len(rows)
    out=dict(dense=full,observations=len(data),unresolved=detail['unresolvedBoundaryHits'],
        tests=sum(r['checked']for r in data),clipped=sum(r['clipped']for r in data),
        survivors=sum(r['survivors']for r in data),unmatched=sum(r['unmatched']for r in data),
        maxContact=max(r['contactError']for r in data),maxEdge=max(o['edgeMax']for r in data for o in r['obs']),
        witnessFrames=len(check),nativeTriangles=sum(r['triangles']for r in check),
        maxY=max((r['maxY']for r in check),default=None),samples=detail.get('samples'))
    assert not out['survivors'] and not out['unmatched']
    if m['detail']:assert len(check)==sum(r['witness']for r in rows) and out['maxY']<=.0001
    deadlines=out['deadlines']=[]
    if full:
        g=data[m['prepare']:]
        out['controlled']=len(g)
        for key in ['credit','geometric']:
            valid=[ok(z['obs'][0],key) for z in g]
            bad=gaps(valid)
            out[key]=dict(passed=sum(valid),below=len(g)-sum(valid),percentBelow=100*(1-sum(valid)/len(g)),
              longest=max((b-a+1 for a,b in bad),default=0),gaps=bad,
              minimum=min((quality.pct(z['obs'][0],key)for z in g if z['obs'][0]['hits']),default=None))
    for sample in detail['deadlines']:
        t={k:sample[k]for k in ['tag','event','step','elapsed']}
        for n in ('48','144'):
            x=sample[n]
            t[n]=dict(hits=x['hits'],old=x['original'],geom=x['geometry'],oldOK=ok(x,'credit'),
                      geomOK=ok(x,'geometric'),phase=x['causes']['phase'],early=x['early'],causes=x['causes'])
        if full and t['step']>=0:
            due=t['step'];index=t['event'];base=origin(rows[index+m['prepare']])
            prior=due-1
            if prior>=0:
                t.update(priorMs=g[prior]['ms']-base,priorGeom=quality.pct(g[prior]['obs'][0],'geometric'),
                    priorOld=quality.pct(g[prior]['obs'][0],'credit'))
            for key in ['geometric','credit']:
                valid=[ok(z['obs'][0],key)for z in g]
                first=next((j for j in range(due,len(g)) if valid[j]),None)
                stable=1+max((j for j in range(due,len(g))if not valid[j]),default=due-1)
                before=next((j for j in range(max(index,0),len(g))if valid[j]),None)
                stamp=lambda j:g[j]['ms']-base if j is not None and j<len(g) else None
                t[key]=dict(firstFromEvent=stamp(before),firstAfterDue=stamp(first),stableAfterDue=stamp(stable),
                    continuousFromEvent=all(valid[max(index,0):]),relapses=sum(not x for x in valid[first:]) if first is not None else None)
        deadlines.append(t)
    out['points']={clock:{n:{key:sum(t[n][key]for t in deadlines if t['tag']==clock)for key in ('oldOK','geomOK')}
       for n in ['48','144']}|dict(total=sum(t['tag']==clock for t in deadlines))for clock in ['500ms','+30']}
    return out
def compare(z):
    old=load(SEVEN/'results/detail.json')
    comparisons=[]
    for key,v in z.items():
        if not key.startswith('final/'):continue
        name=key.split('/')[1];ref=old.get(key)
        local=z.get('reference/'+name)
        if ref is None and local is None:continue
        for tag in ['500ms','+30']:
            prev=[d for d in (ref if ref else local)['deadlines'] if d['tag']==tag]
            cur=[d for d in v['deadlines']if d['tag']==tag]
            assert len(prev)==len(cur),(key,len(prev),len(cur))
            for a,b in zip(prev,cur):
                for n in ['48','144']:
                    p=a[n]['geometry'] if ref else a[n]['geom']
                    passed=ok(a[n],'geometric')if ref else a[n]['geomOK']
                    comparisons.append(dict(route=name,tag=tag,n=n,fromEvent=a['event'],toEvent=b['event'],old=p,
                         now=b[n]['geom'],preserved=not passed or b[n]['geomOK'],won=not passed and b[n]['geomOK']))
    return comparisons
def report():
    zs={}
    for arm in ['reference','final','check']:
        for f in sorted((R/'detail'/arm).glob('*.json.gz')):
            name=f.name[:-8]
            zs[arm+'/'+name]=cohort(arm,name)
    compareData=compare(zs)
    print('Lost prior passes',[x for x in compareData if not x['preserved']])
    save(R/'quality.json',zs);save(R/'preservation.json',compareData)
    lines=['# Observer and geometry validation','','Use the stage 7 observers unchanged. Geometry retains availability, visibility, spacing and vertical tolerance max(0.25 m, 0.008 times horizontal distance). Only the full phase requirement is omitted. At least 95% of reference hits must pass. Zero hits are not a pass. Full sequence metrics count controlled presentations at 48². Checkpoints include the logical +30 and first completed guest presentation at or beyond 500.5 ms. Streaks are contiguous, including any repeated view on a denied command.']
    lines+=table('Full sequences','Run N Geom-pass Below-% Longest Minimum-% Old-pass Old-gap Sky-mean Sky-peak Sky-jump')
    for k,r in zs.items():
        if r['dense']:
            g=r['geometric'];o=r['credit'];s=r['samples']
            row(lines,k,r['controlled'],g['passed'],g['percentBelow'],g['longest'],g['minimum'],o['passed'],o['longest'],s['meanSkyError'],s['peakSky'],s['peakSkyChange'])
    lines+=table('External deadlines','Run Event Clock Step Elapsed-ms Old48 Geometry48 Old144 Geometry144 Phase48 Early48 First-ms Stable-ms Relapses')
    for k,r in zs.items():
        if k.startswith('check/'):continue
        for t in r['deadlines']:
            seq=t.get('geometric',{})
            row(lines,k,t['event'],t['tag'],t['step'],t['elapsed'],t['48']['old'],t['48']['geom'],t['144']['old'],t['144']['geom'],
               t['48']['phase'],t['48']['early'],*[seq.get(f)for f in ['firstAfterDue','stableAfterDue','relapses']])
    lines+=['','First and stable are measured from the command but searched from the deadline onward. Stable requires no further misses through the last controlled presentation, including later maneuvers. Relapses counts all subsequent failing frames. The adjacent pre-deadline sample and first pass from command are in [quality.json](quality.json). See [paired decisions](preservation.json) for each baseline point by event order, clock and grid. Pressure and the fault injection are intentional adverse conditions.']
    lines+=table('Independent surface and witness checks','Run Samples Checked Clipped Survivors Unmatched Contact-m Seam-m EE-frames EE-tri Max-Y-m')
    for k,r in zs.items():
        row(lines,k,*[r[f]for f in ['observations','tests','clipped','survivors','unmatched']],*[f'{r[f]:.9f}'for f in ('maxContact','maxEdge')],r['witnessFrames'],r['nativeTriangles'],f"{r['maxY']:.9f}" if r['maxY']!=None else '–')
    lines+=['','The reference reconstructs the active cut and plan from native state, including collision positions. Selected native streams are also checked directly for count, XYZ, W and order. The validation guest checks conservative envelopes and ownership whenever code executes. Timed runs do not dump all native vertices. Long runs retain full costs and media events with detailed cuts at start and reversals only. See [events](events), [refusal reasons](denials), [lifetimes](paths) and [deadline joins](detail).']
    write('DETAIL.md',lines)
if __name__=='__main__':report()
