"""Join the independent geometry, light, ground contact and page observations."""
from paths18 import *
import collections
import numpy as np
from score18 import csvfile,cases,OUT,runs,visible,at,quant
import roots18

def counters(items,keys):
    return {k:sum(r[k] for r in items)for k in keys.split()}

def area(g,l):
    if g in runs.PROOF:return 'witness'
    if l.endswith('_0'):return 'terrain'
    if g in runs.MAIN:return 'main'
    if l.startswith('pressure'):return 'pressure'
    if g in ('biomes','load','rim','canopy'):return 'added'
    return 'other'

def gather(partial=False,with_rim=True):
    rows=[];entry=[];stream=[];fine=[];supply=[]
    actors=[];buildings=[];levels=[set()for _ in range(3)]
    exposure=[];mesh=[];ring=[];parts=collections.defaultdict(list)
    problems=[];traces=[]
    for g,a,l in list(cases(runs.TIMED,with_rim))+runs.plan(runs.PROOF):
        def read(track):return doc(RESULTS/track/a/(l+'.json'))
        def exists(track):return (RESULTS/track/a/(l+'.json')).is_file()
        if not exists('complete18'):
            if not partial:raise FileNotFoundError((a,l))
            continue
        category=area(g,l)
        timed=category!='witness'
        side='C17c' if a in runs.CONTROLS else 'H18'
        base=dict(group=g,area=category,edition=side,arm=a,test=l,parts=int(l[-1]))
        verified=read('verified18')
        q=read('quality13');s=read('stream13');u=read('timing14');v=read('stats16')
        fingerprint=sha(RESULTS/a/l/'H6.bin.gz')
        assert verified['trace']==q['source']==v['trace']==u['source']==fingerprint
        assert verified['rays']==sha(RESULTS/'rays'/a/(l+'.json.gz'))
        assert v['pop']['all']['reads']==s['stats'].get('issues',0)
        assert v['pop']['all']['readBytes']==s['bytesIssued']
        for pop in ('shown','allShown','moving','panel','preparation','last256'):
            h=q['frames'][pop];m=q['M1'][pop]
            total=h['passed']+h['failed']+h['na']
            if not total:continue
            worst=h.get('worst')
            number=worst[1]/worst[2] if worst and worst[2] else None
            row=dict(**base,phase=pop,records=total,passed=h['passed'],failed=h['failed'],na=h['na'],
                    longest=h['longest'],correct=h['correct'],hits=h['hits'],minCoverage=number,
                    worstStep=worst[0] if worst else None,fullPhasePassed=m['passed'],fullPhaseFailed=m['failed'],
                    **{'cause_'+k:v for k,v in h['badCauses'].items()})
            rows.append(row)
            if pop=='shown' and h['failed']:problems.append(row)
        traces.append(dict(**base,updates=q['recorded'],observed=q['observed'],detailed=len(q['deep']),
                     maxSeam=q['maxSeam'],maxContact=q['maxContact'],maxHeight=q['maxHeightWitness'],
                     witnessTriangles=q['witnessTriangles'],**verified['counts']))
        if timed:
            data,_=at(a,l)
            # Sampled 144-square comparisons include preparation as well.
            for d in q['deep']:
                k=d['k'];n=d['hits']
                fine.append(dict(**base,k=k,visible=int(data[k,1]==2),hits=n,correct=d['good'],holes=d['holes'],
                          passed=None if not n else int(d['good']>=.95*n)))
        for i,e in enumerate(q['entry']):
            record=dict(**base,number=i,phase='relocation' if i else 'startup',requested=e['requestMainMs'])
            for k in ('ready','reveal','firstG95','accepted'):
                step=e.get(k)
                record[k+'Step']=step[0] if step else None
                record[k+'SinceMain']=step[1] if step else None
                record[k+'Ms']=step[1]-e['requestMainMs'] if step else None
            entry.append(record)
        stream.append(dict(**base,**s['stats'],issued=s['bytesIssued'],atPoll=s['bytesAtCompletedPoll'],
             installed=s['bytesInstalled'],returns=len(s['reread']),wait=s['longestUnmetWant'],maxWaiting=s['maxWaiting'],
             slots=s['maxSlots'],terminal=s['terminal']['missing'],pending=s['terminal']['inFlight']))
        if timed and side=='H18' and l.endswith('_3'):
            plant=read('supply18')
            assert plant['trace']==fingerprint
            t=plant['counts']
            totals={k:sum(v) for k,v in t.items()}
            supply.append(dict(**base,frames=plant['frames'],anyGap=plant['anyGap'],worstK=plant['worstK'],
                               worst=plant['worstRays'],**totals))
            actor=read('dragon14')
            actors.extend(dict(**base,pop=pop,**v0)for pop,v0 in actor.items())
            house=read('foot16')
            for pos,ls in enumerate(house['checkedSites']):levels[pos].update(ls)
            buildings.append(dict(**base,**{k:house[k] for k in ('poses','cuts','probes','intersections','misses',
                'inFrameMisses','exposed','terrainOccluded','unresolved','switches','returnVisits','peakSubmitted',
                'largest','k','site')},blocked=len(house['blocked'])))
        if timed:continue
        quality=read('bind18')
        assert quality['trace']==fingerprint and quality['shading']==sha(RESULTS/'shade17'/a/(l+'.json'))
        mesh.extend({**base,**step}for step in quality['steps'])
        for d in read('shade17')['frames']:
            row=dict(d);check=row.pop('projection',{})
            if check:row.update({'projection_'+k:v for k,v in check.items()})
            exposure.append({**base,**row})
        if l.endswith('_0'):continue
        ring.extend({**base,**r}for r in read('rings18'))
        with np.load(RESULTS/'roots18'/a/(l+'.npz'),allow_pickle=False)as data:
            for k in data.files:parts[k].append(data[k])
    summary=dict(checked=len(traces),exceptions=problems,frames={},ground={},detail={})
    for side in ('C17c','H18'):
        for category in ('main','terrain','pressure','added','other','witness','allNormal','rim','canopy','return','regions','biomes','load'):
            def matches(r):
                if r['edition']!=side:return False
                if category=='allNormal':return r['area']in ('main','added','other')
                return r['area']==category or r['group']==category
            items=[r for r in rows if r['phase']=='shown' and matches(r)]
            if not items:continue
            record=counters(items,'records passed failed na correct hits fullPhasePassed fullPhaseFailed')
            lowest=min((r for r in items if r['minCoverage']is not None),key=lambda r:r['minCoverage'],default=None)
            if lowest:
                record.update(worst=lowest['minCoverage'],test=lowest['test'],at=lowest['worstStep'])
            summary['frames'][side+'-'+category]=record
            selected=[r for r in fine if matches(r) and r['visible'] and r['hits']]
            if selected:summary['detail'][side+'-'+category]=dict(n=len(selected),**counters(selected,'passed hits correct holes'))
    if supply:
        summary['coverage']=counters(supply,'frames anyGap inner absent gaps fine missingFine')
        summary['coverage']['exceptions']=[r for r in supply if r['gaps'] or r['missingFine']]
    if buildings:
        record=counters(buildings,'poses cuts probes intersections misses inFrameMisses exposed terrainOccluded unresolved switches returnVisits blocked')
        record.update(levels=list(map(len,levels)),unique=len(set.union(*levels)),sites=[sorted(f) for f in levels])
        with_height=[r for r in buildings if r['largest'] is not None]
        if with_height:record['highest']=max(with_height,key=lambda r:r['largest'])
        summary['town']=record
        summary['actor']={}
        for pop in set(v['pop']for v in actors):
            items=[r for r in actors if r['pop']==pop]
            summary['actor'][pop]=dict(**counters(items,'poses vertices below belowZero grounded offscreen'),
                minClearance=min(r['minClearance']for r in items),worstFrame=max(r['worstFrame']for r in items))
    if mesh:
        summary['mesh']=dict(samples=len(mesh),pressure=sum(bool(r['pressure'])for r in mesh),
              maxAreaError=max(abs(r['areaError'])for r in mesh),maxHeight=max(r['maxGuestY']for r in mesh),
              **counters(mesh,'pairs submitted triangles'))
    if exposure:
        report=counters(exposure,'triangles badSeams badColors badUV repeated unique interpolated submits textured')
        for k in ('maxColorError','maxSeam','maxUV'):report[k]=max(r[k]for r in exposure)
        summary['shading']=report
    if ring:
        summary['summits']=dict(**counters(ring,'count hits positive'),groups=len(ring),
            maxGap=max((r['maxGap']for r in ring if r['maxGap']is not None),default=None))
    if parts:
        a={k:np.concatenate(v) for k,v in parts.items()}
        summary['ground']=roots18.stats(a)
        # Horizontal range makes this a vertical screen-scale estimate,
        # not a visibility test. A covered anchor can still be occluded.
        for name,pick in [('single',a['flag']<16),('herbs',(a['flag']>=16)&(a['flag']<32)),
                          ('canopy',(a['flag']>=36)&(a['flag']<39)&(a['id']<114)),
                          ('knots',(a['flag']>=36)&(a['flag']<39)&(a['id']>=114))]:
            if not pick.any():continue
            confirmed=pick&np.isfinite(a['surface'])
            refError=np.abs(a['y'][pick]-a['master'][pick])
            dy=a['y'][confirmed]-a['surface'][confirmed]
            scaled=np.abs(dy)*388/np.maximum(a['camera'][confirmed],1.)
            summary['ground'][name+'Detail']=dict(n=int(pick.sum()),covered=len(dy),yError=quant(refError),
                separation=quant(abs(dy)),twoPixels=int((scaled>2).sum()),fourPixels=int((scaled>4).sum()))
        # Compare actual placements across all captured cut and LOD changes.
        # Group objects have their own tier keys, micro and 8 m records use
        # only their fixed world position, and peaks use the source index.
        for name,flag in [('locations',a['flag']<16),('micro',(a['flag']>=16)&(a['flag']<32)),
                          ('landmarks',a['flag']>=64)]:
            if not flag.any():continue
            grid=np.column_stack([a[k][flag]for k in ('x','z')])
            coords,first,inv,count=np.unique(grid,axis=0,return_index=True,return_inverse=True,return_counts=True)
            drift={k:float(np.max(np.abs(a[k][flag]-a[k][flag][first][inv])))for k in ('y','size','word')}
            summary['ground'][name+'Repeats']=dict(unique=len(coords),revisited=int(sum(count>1)),
                                                observations=int(flag.sum()),maxDifference=drift)
    print('Checks',len(traces),'G95 exceptions',[(q['arm'],q['test'],q['failed'])for q in problems])
    if not partial:
        for name,ls in [('quality',rows),('arrival',entry),('streams',stream),('fine',fine),('supply',supply),
              ('actors',actors),('buildings',buildings),('light',exposure),('topology',mesh),('rings',ring),('observed',traces)]:
            csvfile(name,ls)
        save(OUT/'quality.json',summary)
    return summary

if __name__=='__main__':
    s=gather('--partial'in sys.argv,'--no-rim'not in sys.argv)
    for k in ('H18-main','H18-added','C17c-main'):print(k,s['frames'].get(k))
    print('Supply',str(s.get('coverage'))[:250],'Light',s.get('shading'))
