"""Join paired frames at the same requested position, view and phase, preserving duplicate visits."""
from collections import defaultdict,deque,Counter
import gzip
import json
from lab14 import *
import timing14

def aligned(left,right,label,right_label=None):
    seen=[]
    for arm,run_label in ((left,label),(right,right_label or label)):
        m,_,rows=read(RESULTS/arm/run_label)
        seen.append((m,[r for r in rows[m["prepare"]:] if not r["screen"]&1]))
    a,b=(r for _,r in seen);lookup=defaultdict(deque)
    def key(r):return tuple(round(r[k],4) for k in ("px","pz","yaw","pitch","h"))+(r["legs"],)
    for r in b:lookup[key(r)].append(r)
    count=Counter();clock=[];pack=[];stable=[]
    for r in a:
        candidates=lookup.get(key(r))
        if not candidates:continue
        s=candidates.popleft();count["pilotPose"]+=1
        if not all(abs(r[k]-s[k])<=.0001 for k in ("x","z","eye","yaw","pitch")):continue
        count["sameCamera"]+=1
        if r["tri"]!=s["tri"] or r["kept"]!=s["kept"] or r["terrainBags"]!=s["terrainBags"]:continue
        count["sameWork"]+=1
        if "active" not in r or "active" not in s:continue
        count["bothCuts"]+=1
        if not np.array_equal(r["active"],s["active"]) or not np.array_equal(r["plan"],s["plan"]):continue
        count["samePublicationPlanAndWork"]+=1
        clock.append((s["service"]-r["service"])/MS);pack.append((s["pack"]-r["pack"])/MS)
        if r["pressure"] and s["pressure"]:stable.append(pack[-1])
    def dist(xs):return dict(n=len(xs),median=float(np.median(xs)),mean=float(np.mean(xs))) if xs else dict(n=0)
    return dict(control=left,finalist=right,total=[len(a),len(b)],matches=dict(count),serviceDeltaMs=dist(clock),packDeltaMs=dist(pack),pressurePackDeltaMs=dist(stable))

def repeated(arm,speed):
    lookup=defaultdict(deque);g=[]
    for rep in (1,2):
        m,_,rows=read(RESULTS/arm/f"nw-{speed}-q{rep}_10_1_0")
        g.append([r for r in rows[m["prepare"]:] if not r["screen"]&1])
    keys=("px","pz","x","z","eye","yaw","pitch","h")
    def key(r):return tuple(round(r[k],4) for k in keys)+(r["legs"],)
    for r in g[1]:lookup[key(r)].append(r)
    matched=both=ordinary=longest=streak=0;last=(-2,-2);examples=[]
    for r in g[0]:
        bucket=lookup.get(key(r))
        if not bucket:continue
        s=bucket.popleft();matched+=1
        over=min(r["service"],s["service"])/MS>10
        short=over and max(r["align"],s["align"])/MS<=.25
        both+=over;ordinary+=short
        steps=r["k"],s["k"]
        if short:
            streak=streak+1 if steps==(last[0]+1,last[1]+1) else 1
            longest=max(longest,streak)
            examples.append(dict(steps=steps,service=[r["service"]/MS,s["service"]/MS],pack=[r["pack"]/MS,s["pack"]/MS],
                align=[r["align"]/MS,s["align"]/MS],pose=[r[k] for k in keys],tri=[r["tri"],s["tri"]],phase=r["legs"]))
        else:streak=0
        last=steps
    out=RESULTS/"repeated14"/f"{arm}-{speed}.json.gz";out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(gzip.compress(json.dumps(examples,separators=(",",":")).encode(),mtime=0))
    return dict(matched=matched,bothOver=both,bothWithShortAlign=ordinary,longest=longest,
        worst=max(examples,key=lambda r:min(r["service"]),default=None))

def pooled(arm,labels):
    sections=defaultdict(list)
    for label in labels:
        m,_,rows=read(RESULTS/arm/label)
        for tag,g in timing14.populations(rows,m["prepare"]).items():sections[tag].append(g)
    limit=10 if labels[0].endswith("_0") else GAME
    out={}
    for tag,groups in sections.items():
        total=[r for g in groups for r in g]
        entry=timing14.stats(total,"service",limit)
        entry["streak"]=max((timing14.stats(g,"service",limit).get("streak",0) for g in groups),default=0)
        out[tag]=entry
    return dict(labels=labels,groups=out)

def archive():
    folder=Path(os.environ["H2ROOT"])/"Etap13/praca/results/terrainTimeB/nw-20-q1_10_1_0"
    m,_,rows=read(folder);sets=defaultdict(list);prev=False
    for r in rows:
        cur=bool(r["pressure"]);s=("sustained" if prev else "enter") if cur else ("exit" if prev else "clear")
        if r["k"]>=m["prepare"] and not r["screen"]&1:sets[s].append(r)
        prev=cur
    counts={s:dict(n=len(g),meanPack=float(np.mean([r["pack"]/MS for r in g])),over=sum(r["service"]/MS>10 for r in g)) for s,g in sets.items()}
    assert [(counts[s]["n"],counts[s]["over"]) for s in timing14.STATES]==[(5605,6),(34,34),(866,760),(34,13)]
    save(RESULTS/"archival-counter14.json",dict(source=digest(folder/"H6.bin.gz"),counts=counts))
def comparisons():
    result={}
    for left,right in (("A13","B14"),("terrainA","terrainB"),("A13x","B14x"),("eastReturnA","eastReturnB")):
        labels=sorted(set(p.parent.name for p in (RESULTS/left).glob("*/summary.json"))&set(p.parent.name for p in (RESULTS/right).glob("*/summary.json")))
        for label in labels:
            if "film" not in label:result[left+"/"+right+"/"+label]=aligned(left,right,label)
    save(RESULTS/"paired14.json",result)
    repeat={f"{a}/{s}":repeated(a,s) for a in ("terrainA","terrainB") for s in (20,40)}
    save(RESULTS/"repeats14.json",repeat)
    pools={}
    for a,l in (("A13",3),("B14",3),("terrainA",0),("terrainB",0)):
        for s in (20,40):
            for case in (["speed","nw-"] if not l else ["speed"]):
                labels=sorted(p.parent.name for p in (RESULTS/a).glob(f"{case}{s}-q*_10_1_{l}/summary.json"))
                if labels:pools[f"{a}/{case}{s}"]=pooled(a,labels)
    save(RESULTS/"pooled14.json",pools)
if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="archive":archive()
        elif job=="nw":save(RESULTS/"repeats14.json",{f"{a}/{s}":repeated(a,s) for a in ("terrainA","terrainB") for s in (20,40)})
        elif job=="all":comparisons()
