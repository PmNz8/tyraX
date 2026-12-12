"""Reconstruct posed vertices, bottom edges, and camera sight lines off-console."""
import time,sys
from matrix17 import TIMED,medium,plan,ready,WORK,RESULTS,read_json,save
from rollup16 import series
import geometry16

def jobs():
    return [(g,a,l) for g,a,l in plan(TIMED) if l.endswith('_3') and medium(a)=='candidate']

def check(a,l):
    for sub,mod in [('dragon14',geometry16.dragon14),('foot16',geometry16.foot16)]:
        path=RESULTS/sub/a/(l+'.json')
        if not path.is_file():mod.inspect(a,l)
        assert path.is_file()
def summarize():
    dst=RESULTS/'tables';dst.mkdir(exist_ok=True,parents=True)
    records=[];poses=[]
    coverage=[set() for _ in range(3)]
    for g,a,l in jobs():
        world=read_json(RESULTS/'foot16'/a/(l+'.json'))
        d=read_json(RESULTS/'dragon14'/a/(l+'.json'))
        key=dict(group=g,arm=a,label=l)
        for i,s in enumerate(world['checkedSites']):coverage[i].update(s)
        records.append(dict(**key,**{k:world[k] for k in ('poses','cuts','probes','intersections','misses','inFrameMisses',
            'exposed','terrainOccluded','unresolved','switches','returnVisits','peakSubmitted','largest')},blocked=len(world['blocked'])))
        for pop,data in d.items():poses.append(dict(**key,pop=pop,**data))
    series(dst/'actor.csv',poses);series(dst/'foundation.csv',records)
    summary={k:sum(r[k] for r in records) for k in ('cuts','probes','intersections','misses','inFrameMisses',
            'exposed','terrainOccluded','unresolved','switches','returnVisits','blocked')}
    summary.update(sitesByLevel=list(map(len,coverage)),unique=len(set.union(*coverage)),
                   highest=max(r['largest'] for r in records if r['largest'] is not None))
    actor={}
    for pop in ['walking','transition','flying','all']:
        rows=[r for r in poses if r['pop']==pop]
        actor[pop]={k:sum(r[k] for r in rows) for k in ('poses','vertices','below','belowZero','offscreen','grounded')}
        actor[pop].update(minClearance=min(r['minClearance'] for r in rows),worstFrame=max(r['worstFrame'] for r in rows))
    save(dst/'contact.json',dict(actor=actor,foundation=summary))
    print('Contact',actor,'foundations',summary)
def main(watch):
    pending=jobs()
    while pending:
        start=len(pending)
        for g,a,l in list(pending):
            if ready(a,l):
                check(a,l)
                pending.remove((g,a,l))
        if pending and not watch:return
        if start==len(pending):
            if (WORK/'stop-observer').exists():return
            time.sleep(10)
    summarize()
if __name__=='__main__':main('--watch' in sys.argv)
