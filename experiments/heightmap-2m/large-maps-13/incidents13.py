"""Match late service, optical/FINISH overlaps and lost presentations to the control at the nearest command."""
from bisect import bisect_left
from collections import defaultdict, Counter
import gzip
import json
from lab13 import *

def pose(r):
    return tuple(round(r[k],4) for k in ("px","pz","yaw","pitch","h"))+(r["legs"],)

def small(r):
    keys="k i legs px pz h yaw pitch screen service whole interval end choose io publish bake pack send drain align clear request finishWait actorTicks objectTicks terrainRelease modelRelease inflight issued packets qwords terrainBags objectBags missing busy start done evicted resident n count tri pressure kept moved reason"
    return {k:r[k] for k in keys.split()}

def compare(arm,ref,label):
    _,_,a=read(RESULTS/ref/label);_,_,b=read(RESULTS/arm/label)
    index=defaultdict(list)
    for r in a:index[pose(r)].append(r["k"])
    reveal=lambda rows:next((r["k"] for r in rows if not r["screen"]&1),0)
    offset=reveal(a)-reveal(b)
    limit=GAME if b[0]["parts"] else 10.
    records=[];causes=Counter()
    for r in b:
        slow=r["service"]/MS>limit
        lost=r["k"] and r["interval"]/MS>1.5*GAME
        sync=r["align"]/MS>2
        if not (slow or lost or sync):continue
        k=r["k"];expected=min(len(a)-1,max(0,k+offset))
        ids=index.get(pose(r),[])
        if ids:
            j=bisect_left(ids,expected)
            candidate=min(ids[max(j-1,0):j+1] or ids[-1:],key=lambda v:abs(v-expected))
        else:candidate=expected
        s=a[candidate]
        group="align" if sync else "prefix" if r["pressure"] else "other"
        if slow:causes[group]+=1
        records.append(dict(step=k,matchingPose=bool(ids),A=small(s),B=small(r),neighbours=[small(v) for v in b[max(0,k-1):k+2]],
            serviceOver=bool(slow),intervalLost=bool(lost),align=bool(sync),deltaMetres=float(np.hypot(s["px"]-r["px"],s["pz"]-r["pz"]))))
    out=RESULTS/"matched-incidents"/arm/(label+".json.gz");out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(gzip.compress(json.dumps(records,separators=(",",":")).encode(),compresslevel=5,mtime=0))
    return dict(records=len(records),samePose=sum(q["matchingPose"] for q in records),slowByContext=dict(causes),
        maxAlign=max(r["align"]/MS for r in b),maxService=max(r["service"]/MS for r in b))
if __name__=="__main__":
    table={}
    for arm,normal,extended in [("B13","A12","A12r"),("terrainTimeB","terrainTimeA","terrainTimeA")]:
        for path in (RESULTS/arm).glob("*/run.json"):
            cfg=list(map(int,load(path)["config"].split()))
            if cfg[-1]:continue
            ref=extended if cfg[0]>=30 else normal
            if (RESULTS/ref/path.parent.name/"run.json").exists():
                table[arm+"/"+path.parent.name]=compare(arm,ref,path.parent.name)
    save(RESULTS/"incident-index.json",table)

