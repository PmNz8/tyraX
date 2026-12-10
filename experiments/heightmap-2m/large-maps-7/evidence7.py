"""Reduce accepted, cancelled and censored requests and independent safety checks."""
from metrics7 import *
def requests(arm,name,lines):
    folder=R/arm/name
    m,_,rows=read(folder)
    evt=loadz(R/'events'/arm/(name+'.json.gz'))
    records=evt['requests'];report=evt['report'];complete=report['completeDemand']
    def clock(i,k):
        r=rows[i+m['prepare']]
        return origin(r)+sum(r[f] for f in PHASE[:PHASE.index(k)+1])/MS
    cohorts={}
    for phase,pred in [('all',lambda i:True),('prep',lambda i:i<0),
                       ('fault' if name=='fault' else 'game',lambda i:i>=0)]:
        items=[x for x in records if pred(x['start'])]
        if not items:continue
        ok=[x for x in items if x['state']=='installed']
        counts=Counter(x['state']for x in items)
        def elapsed(a,b):
            return describe([x[b]-x[a] for x in ok if a in x])
        def first(k):
            return describe([clock(x[k],'contact' if k=='collision' else 'bake')-x['installMs'] for x in ok if x[k] is not None])
        unused=[x for x in ok if x['mesh'] is None and x['collision'] is None]
        info=dict(issued=len(items),outcomes=dict(counts),unique=len({x['page'] for x in ok}),
            dropped=sum(pred(x['queued'])for x in evt['dropped']) if complete else None,
            openDemand=sum(pred(x['queued']) for x in evt['waiting']) if complete else None,
            noObservedUse=len(unused),unusedEvicted=sum(x['retired'] is not None for x in unused) if complete else None,
            queue=elapsed('queueMs','submitMs') if complete else None,read=elapsed('submitMs','pollMs'),
            install=elapsed('pollMs','installMs'),latency=elapsed('submitMs','installMs'),
            collision=first('collision'),mesh=first('mesh') if complete else None,
            discardedPoll=describe([x['pollMs']-x['submitMs'] for x in items if x['state']!='installed' and 'pollMs' in x]))
        cohorts[phase]=info
        def stat(f,key='mean'):return (info[f]or {}).get(key,'-')
        if phase=='all' or m['prepare']:
            row(lines,arm,name,phase,len(items),len(ok),counts['stale'],counts['failed'],counts['blocked'],counts['pending'],
                info['dropped'] if complete else '-',info['openDemand']if complete else '-',len(unused) if complete else '-',
                stat('queue'),stat('read'),stat('install'),stat('latency'),stat('latency','p95'),stat('latency','maximum'),stat('collision','n'),stat('mesh','n'))
    assert len(records)==summary(folder)['reads']
    game=rows[m['prepare']:]
    ready=next((x for x in game if x['moved']>0),None)
    return dict(audit=report,cohorts=cohorts,
        firstAccepted=None if not ready else dict(step=ready['i'],start=origin(ready)-origin(game[0]),flip=ready['ms']-origin(game[0])),
        lastHold=max((r['i'] for r in game if r['reason'] and r['asked']),default=None),
        slotCount=len({x['slot']for x in records if 'slot'in x}),oldest=max((x.get('generation',0)for x in records),default=0))
def quality(arm,name,lines):
    data=loadz(R/'quality'/arm/(name+'.json.gz'))
    direct=[x for x in data if 'maxY'in x]
    closed=[x['closed']for x in data if 'closed'in x]
    obs=[o for x in data for o in x['obs']]
    report=dict(cuts=len(data),direct=len(direct),witnessTriangles=sum(x['triangles'] for x in direct),
        maxY=max((x['maxY']for x in direct),default=None),edgeMax=max(o['edgeMax']for o in obs),
        checks=sum(x['checked'] for x in data),culled=sum(x['culled'] for x in data),survivors=sum(x['survivors']for x in data),
        unmatched=sum(x['unmatched']for x in data),contact=max(x['contactError']for x in data),
        closed=len(closed),maxArea=max(x['areaError']for x in closed),seam=max(x['maxY']for x in closed),
        missing=sum(x['missing']for x in obs),extra=sum(x['extra']for x in obs),
        streamChecks=sum(o['stream']>=0 for o in obs))
    assert report['survivors']==report['unmatched']==0
    row(lines,arm,name,*[report[k] if report[k]is not None else '-' for k in ('cuts','direct','witnessTriangles','checks','culled','survivors','closed','missing','extra')],
        *[f"{1000*report[k]:.6f}" if report[k] is not None else '-' for k in ('maxY','contact','seam','edgeMax')])
    return report
def main():
    report={};observations={}
    lines=['# DVD requests and independent geometry checks','','All times in modelled guest ms. Request cohorts use the issue step. Demand drops and open demand use entry instead. An item can still have an outstanding read when its demand disappears. Do not add these columns. Prep and game subdivide all. Times summarize installed items with measured endpoints. Every other outcome, including an incomplete poll, stays in the denominator of the count table.']
    lines+=table('Requests','Arm Case Period Issued Installed Stale Failed Blocked Pending Dropped Open Unused Queue Poll Install Total P95 Max Contact-N Mesh-N')
    for arm in ['control','final']:
        for f in sorted((R/'events'/arm).glob('*.json.gz')):
            name=f.name[:-8]
            if name.startswith('gs'):continue
            report[arm+'/'+name]=requests(arm,name,lines)
    lines+=['','Queue runs from demand observed at the decision boundary to issue. Poll spans issue to observed completion. Install spans observation to publication in the slot. Total measures issue to installation directly. Contact and mesh count installed generations with at least one such use. A page may serve both. Unused means neither use observed by the end, including pages still resident. Long-run mesh and queue fields have gaps and are omitted. See [audit.json](audit.json) for cohort sizes, first uses, limits on admission, slot reuse and alignment uncertainty.']
    lines+=table('Independent observations','Arm Case States Witnesses Native-tri Bounds Culled Survived Closed Missing Extra Y-mm Contact-mm Seam-mm Edge-mm')
    for arm in ['control','final','check']:
        for f in sorted((R/'quality'/arm).glob('*.json.gz')):
            name=f.name[:-8]
            observations[arm+'/'+name]=quality(arm,name,lines)
    lines+=['','Direct witnesses compare the EE stream on that very publication with a rebuild of its plan and active phases. X, Z and W must match exactly. Every witness checks Y to 0.1 mm. Contact compares the reconstructed and guest surfaces. Admission itself uses a different 250 mm limit. Closed counts independent incidence and area checks on full cuts. Missing and extra count differences from the master ray silhouette at both resolutions, including around the horizon. Stream comparisons check against the actual cut. Culled counts conservative rejects, Survived counts erroneous rejects after an independent clip. No observation here constitutes continuous physical pixel coverage.']
    lines+=table('Flight screen diagnostics','Build Mask Mean Over10 P95 Maximum Peak-heap Old48 Geometry48 Old144 Geometry144')
    timing=json.loads((R/'timing.json').read_bytes());screen={}
    for arm in ['control',*SCREENS]:
        z=loadz(R/'quality'/arm/'flight-1.json.gz')
        samples=[x['obs']for x in z if any(tag=='500ms'for _,tag,_ in x['events'])]
        assert len(samples)==7
        scores=[[pct(o,k)for pair in samples for o in [pair[i]]]for i in [0,1]for k in ['credit','geometric']]
        screen[arm]=scores
        rec=timing[arm+'/screen'];s=rec['service']
        row(lines,arm,summary(R/arm/'flight-1')['variant'],s['mean'],s['over'],s['p95'],s['maximum'],rec['peakHeap'],*[sum(v>=95 for v in group)for group in scores])
    lines+=['','Single-run screens use the stage 6 disc with an external ELF. Each score is out of seven. Control here is its first paired flight. The qualification repeats use the final disc.']
    save(R/'audit.json',dict(requests=report,observations=observations,screens=screen))
    write('AUDIT.md',lines)
if __name__=='__main__':main()
