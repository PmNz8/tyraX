"""Measure persistent visible spatial demands from birth, including misses and right censoring."""
import argparse,csv,gzip,json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from decode import read

def ancestors(n):
    while n:
        n=(n-1)//4
        yield n

def main(run,targets,out):
    out.mkdir(exist_ok=True,parents=True)
    n,events,masks=read(run)
    with gzip.open(targets,'rt') as h:
        wanted=[{int(i):int(m) for i,m in (k.split(':') for k in row[1].split())} for row in list(csv.reader(h))[1:]]
    assert len(wanted)==n
    with gzip.open(run/'guest/frames.csv.gz','rt') as h:rows=list(csv.DictReader(h))
    clock=np.cumsum([int(r['clock_period'])/294912 for r in rows])
    masksById={0:0};openNeeds={};done=[];totals=Counter();series=[]
    stages=defaultdict(list)
    for f in range(n):
        for kind,node,gen,birth,detail in events[f]:
            if kind in (4,10):masksById[node]=detail&15
            if kind in (1,2,3,4,5,6):stages[node].append((f,kind,gen))
        cut=set(masks(f,2));draw=set(masks(f,3));ideal=set(masks(f,0))
        assert draw<=cut
        finer={a for i in draw for a in ancestors(i)}
        target=set(wanted[f].items())
        for key in list(openNeeds):
            if key not in target:
                row=openNeeds.pop(key);row.update(end=f,exit='mask changed' if key[0] in wanted[f] else 'left target');done.append(row)
        counts=Counter()
        for i,m in target:
            # Descendant cuts cover the complete parent by construction. A visible
            # descendant must actually have been drawn. Coarse stitch edges on a
            # finer level still retain at least the requested edge sample spacing.
            exact=i in draw and masksById[i]==m
            sufficient=(i in finer) or (i in draw and masksById[i]&~m==0)
            r=openNeeds.setdefault((i,m),dict(node=i,mask=m,birth=f,first=None,exactFirst=None))
            if exact and r['exactFirst'] is None:r['exactFirst']=f
            if sufficient and r['first'] is None:r['first']=f
            counts['exact']+=exact;counts['sufficient']+=sufficient
        for key,v in [('ideal',len(ideal)),('idealDrawn',len(ideal&draw)),('targets',len(target)),*counts.items()]:totals[key]+=v
        series.append((f,len(target),counts['exact'],counts['sufficient'],len(ideal),len(ideal&draw),len(cut),len(draw)))
    for row in openNeeds.values():row.update(end=n,exit='capture end');done.append(row)
    for r in done:
        b,e=r['birth'],r['end'];first=r['first'];r['duration']=e-b
        r['delayFrames']=None if first is None else first-b
        r['delayMs']=None if first is None else float(clock[first]-clock[b])
        r['held30']=e-b>=30;r['within30']=first is not None and first-b<=30
        r['status']=('delivered' if first is not None else 'unfulfilled at end' if e==n else 'changed' if r['exit']=='mask changed' else 'left view or budgeted target')
        # Exact node lifecycle events alongside spatially sufficient first draw.
        ev=[x for x in stages[r['node']] if b<=x[0]<e]
        for kind,key in [(1,'admit'),(2,'read'),(3,'ready'),(4,'publish'),(5,'firstSubmit'),(6,'cancel')]:
            r[key]=next((x[0] for x in ev if x[1]==kind),None)
    def write(name,keys,rows):
        with gzip.open(out/(name+'.csv.gz'),'wt',newline='') as h:
            w=csv.writer(h);w.writerow(keys);w.writerows(rows)
    write('node-frames',['frame','target','exact','sufficient','idealAll','idealDrawn','cut','drawn'],series)
    keys=list(done[0]);write('episodes',keys,([r[k] for k in keys] for r in done))
    held=[r for r in done if r['held30']];ok=sum(r['within30'] for r in held)
    ms=[r['delayMs'] for r in done if r['delayMs'] is not None]
    summary=dict(episodes=len(done),states=dict(Counter(r['status'] for r in done)),exit=dict(Counter(r['exit'] for r in done)),
        held30=len(held),within30=ok,fraction=ok/max(1,len(held)),heldUnfulfilled=sum(r['first'] is None for r in held),
        short=len(done)-len(held),shortRightCensored=sum(not r['held30'] and r['exit']=='capture end' for r in done),
        exactWithin30Held=sum(r['exactFirst'] is not None and r['exactFirst']-r['birth']<=30 for r in held),
        successfulMsP95=float(np.percentile(ms,95)) if ms else None,totals=totals,holdLast=series[-1])
    (out/'deadlines.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('run','targets','out'):p.add_argument(k,type=Path)
    a=p.parse_args();main(a.run,a.targets,a.out)
