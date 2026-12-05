"""Summarize complete clock series, bounded refusals, optical funding and the stationary queue."""
import argparse,csv,gzip,itertools,json,sys
from collections import Counter
from pathlib import Path
import numpy as np
from decode import read
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'stage2study'))
from clock_report import compare,read_frames

def clocks(run):
    result=compare(run);r=read_frames(run/'guest/frames.csv.gz')
    paced=(run/'STAGE2.CFG').read_text().split()[6]=='0'
    work=(r['clock_loop']-(r['clock_stall'] if paced else 0))/294912
    failures=np.flatnonzero(work[1:]>10)+1
    seq=[(int(g[0]),len(g)) for _,it in itertools.groupby(enumerate(failures),lambda x:x[1]-x[0]) if (g:=[x[1] for x in it])]
    result.update(paced=paced,workingClock='loop minus recorded present stall' if paced else 'full loop',
        workMaxFrame=1+int(np.argmax(work[1:])),workOver10=int(len(failures)),workOver10Runs=seq,
        workClock=dict(zip(('p50','p95','p99','p999','max'),map(float,np.percentile(work[1:],[50,95,99,99.9,100])))))
    result['hotWindows']={}
    for f in set([int(result['workMaxFrame']),1080,1188,1980]) & set(range(len(r))):
        result['hotWindows'][f]={k:float(r[k][f])/294912 for k in ('clock_loop','clock_period','clock_stall','clock_end','q_select','q_prepare','q_submit','q_decode')}
        result['hotWindows'][f].update({k:int(r[k][f]) for k in ('q_bags','q_records','clock_stride1','clock_stride2','q_geometryDone','q_queue','q_cutHash')})
    return result

def diagnostics(run,out):
    n,events,masks=read(run);frames=read_frames(run/'guest/frames.csv.gz')
    traces=[];funds=[];openNeed=None
    for f in range(n):
        group=None
        for kind,node,b,c,d in events[f]:
            if kind==55:
                group=dict(frame=f,target=node,actualParent=b,reason=c,projectedPx=d/1000,variants=[])
                traces.append(group)
            elif group is not None and node==group['target']:
                if kind==56:group.update(occupied=b,reclaimable=c,peakSlots=d)
                if kind==57:group.update(incomingBytes=b,protectedBytes=c,largestFreeBytes=d)
                if kind==58:group.update(published=b,pinned=c>>16,held=c&65535,fence=d)
                if kind==59:group.update(afterTriangles=b,beforeTriangles=c,eyeToAABB=d/1000)
                if kind==60:group['variants'].append([c,d])
            if kind==52:
                if openNeed and openNeed['target']==node:
                    openNeed['donors'].append(b)
                else:
                    if openNeed:openNeed.update(end=f,status='replaced');funds.append(openNeed)
                    openNeed=dict(target=node,birth=f,donors=[b])
            if kind==53 and openNeed and node==openNeed['target']:
                openNeed.update(end=f,status={0:'served',1:'invalidated',2:'superseded'}.get(d,'other'))
                funds.append(openNeed);openNeed=None
    if openNeed:openNeed.update(end=n,status='censored');funds.append(openNeed)
    out.mkdir(exist_ok=True,parents=True)
    with gzip.open(out/'refusals.json.gz','wt') as h:json.dump(traces,h,separators=(',',':'))
    with gzip.open(out/'funding.json.gz','wt') as h:json.dump(funds,h,separators=(',',':'))
    concrete=[r for r in traces if r['reason']==4 and r['eyeToAABB']<=96 and r['target']==r['actualParent'] and
              r['protectedBytes']+r['incomingBytes']<=3*1024**2 and r['afterTriangles']<=15000]
    rr=dict(frames=n,reservations=len(funds),fundingStates=dict(Counter(r['status'] for r in funds)),
        physicalNearExamples=concrete[:8],sampledReasonCombinations=dict(Counter(r['reason'] for r in traces)),
        means='bit 1 topology, 2 visible cost, 4 descriptors, 8 arena, 16 unavailable data, 32 future legal exit',
        refusalSampling='increasing projected error among rejected candidates every 60 observed frames; overlapping counters are not added')
    if n==2040:
        q=frames[1800:1920]
        rr['terminalHold']=dict(queueSizes=dict(Counter(map(int,q['q_queue']))),
          totals={k:int(q[k].sum()) for k in ('q_splits','q_merges','q_geometryDone','q_decode','q_realReads','q_cancels','q_denied')},
          maxPrepMs=float(max(q['q_prepare']))/294912,minPrepMs=float(min(q['q_prepare']))/294912,
          resumePublications=int(frames['q_splits'][1920:].sum()+frames['q_merges'][1920:].sum()))
    (out/'diagnostic.json').write_text(json.dumps(rr,indent=2))
    return rr
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['clock','diagnostic']);p.add_argument('run',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args()
    if a.action=='clock':
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(clocks(a.run),indent=2))
    else:diagnostics(a.run,a.out)
