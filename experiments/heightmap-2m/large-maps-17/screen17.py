"""Summarize exploratory pilots in the separate screening work directory."""
import csv,sys
import numpy as np
from compare16 import frames,WORK,RESULTS,read_json
from bake17 import save
from lab16 import read

def collect(folder):
    folder.mkdir(exist_ok=True,parents=True)
    records=[]
    for p in sorted((RESULTS/'stats16').glob('*/*.json')):
        r=read_json(p)
        root=RESULTS/r['arm']/r['label']
        b=read_json(root.parent/'build.json')
        if b['validation'] or int(read_json(root/'run.json')['config'].split()[-1]):continue
        pop=r['pop']['visible']
        if not pop['n']:continue
        settings={k:b.get(k+'17','') for k in ('parent','bake','detail','haze','near','fast','mip','prime','trial')}
        records.append(dict(name=r['arm'],label=r['label'],**settings,n=pop['n'],**pop['service'],
            over10=pop['over10'],late=pop['late'],lost=pop['lost'],maxHeap=read_json(root/'summary.json')['tail']['heap'],
            gs=pop['bytesGS']['peak'],trace=r['trace']))
    with (folder/'pilots.csv').open('w',encoding='utf-8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=records[0].keys(),lineterminator='\n')
        out.writeheader();out.writerows(records)
    pairs=[]
    for before,after in [('primeX','shiftX'),('heroX','boxX')]:
        for p in sorted((WORK/'runs'/after).glob('*-img*/elf/H6.gs')):
            label=p.parents[1].name
            a,b=(frames(arm,label) for arm in (before,after))
            assert a.shape==b.shape
            rows=[read(RESULTS/arm/label)[-1] for arm in (before,after)]
            stride=int(read_json(RESULTS/before/label/'run.json')['config'].split()[-1])-1000
            different=(a!=b).any(3).sum((1,2))
            changes=[]
            for j in np.flatnonzero(different):
                k=int(j)*stride
                changes.append(dict(k=k,pixels=int(different[j]),nodes=[r[k]['n'] for r in rows]))
            pairs.append(dict(before=before,after=after,label=label,count=len(a),changes=changes))
    save(folder/'reuse.json',pairs)
    print(len(records),'timed screens',sum(q['count'] for q in pairs),'GS comparisons',flush=True)
if __name__=='__main__':
    from pathlib import Path
    collect(Path(sys.argv[1]))
