"""Reduce complete runs. Preserve non-timing classes, admissions, actual work and event contexts."""
from lab12 import *
import struct,itertools,math,gzip,statistics
from collections import Counter
import numpy as np
from entry11 import holds
from metrics7 import bank

PHASES="control choose io publish bake pack contact begin uv send drain align terrainRelease modelRelease actorTicks objectTicks modelSend service end whole interval".split()
def dist(groups,limit):
    groups=[np.asarray(g,dtype="f8") for g in groups if len(g)]
    if not groups:return None
    a=np.concatenate(groups)
    return dict(n=len(a),mean=a.mean().item(),median=float(np.median(a)),p95=float(np.percentile(a,95)),
        p99=float(np.percentile(a,99)),maximum=float(a.max()),over=int((a>limit).sum()),
        streak=max(max((len(list(v)) for flag,v in itertools.groupby(g>limit) if flag),default=0) for g in groups))

def stats(groups):
    g=next((x for x in groups if x),None)
    if not g:return None
    limit=GAME if g[0]["parts"] else 10.
    values={k:dist([[r[k]/MS for r in rows if k!="interval" or r["k"]>0] for rows in groups],
                  limit if k=="service" else 1.5*GAME if k=="interval" else math.inf) for k in PHASES}
    rows=list(itertools.chain.from_iterable(groups))
    intervals=[r["interval"]/MS for r in rows if r["k"]]
    dt=sum(r["interval"] for r in rows)/MS
    return dict(stats=values,limit=limit,lost=sum(max(0,round(t/GAME)-1) for t in intervals),
        moved=sum(r["moved"] for r in rows),asked=sum(r["asked"] for r in rows),
        withheld=sum(bool(r["asked"] and r["reason"]) for r in rows),durationMs=dt,
        mps=1000*sum(r["moved"] for r in rows)/dt,
        work={k:dict(min=min(r[k] for r in rows),max=max(r[k] for r in rows),
                     sum=sum(r[k] for r in rows)) for k in
            "tri n count actors submitted decor animTicks materials terrainBags objectBags seq reused rebuilt resident bytesGS".split()})

def clean(r):
    return {k:v for k,v in r.items() if k not in ("want","plan","active") and (not isinstance(v,float) or math.isfinite(v))}

def media(rows):
    slots={};removed=set();reread=set();seen=set();requests=set();details=[]
    for r in rows:
        if r["start"]!=NONE:
            requests.add(r["start"])
            if r["start"] in removed:reread.add(r["start"])
        if r["late"]:assert r["done"]==NONE
        if r["done"]!=NONE:
            assert slots.get(r["slot"],NONE)==r["evicted"] and r["slot"]<51
            if r["evicted"]!=NONE:removed.add(r["evicted"])
            slots[r["slot"]]=r["done"];seen.add(r["done"])
            details.append([r["i"],r["slot"],r["done"],r["evicted"],r["generation"]])
        assert r["resident"]==len(slots)<=51
        if "active" in r:
            resident=set(slots.values())
            assert all(bank(int(k)) in resident for k in r["active"][:,0])
        assert r["tri"]<=r["cap"] and r["n"]<=192
    return dict(requests=sum(r["start"]!=NONE for r in rows),distinctRequested=len(requests),
        installs=len(details),distinct=len(seen),evicted=sum(r["evicted"]!=NONE for r in rows),
        differentReread=len(reread),cancel=sum(r["cancel"] for r in rows),late=sum(r["late"] for r in rows),
        invalid=sum(r["invalid"] for r in rows),pending=rows[-1]["busy"]!=NONE,peak=len(slots),
        installations=details,legs=rows[-1]["legs"])

def category(arm,label,info):
    if label=="disc":return "disc"
    if int(info["config"].split()[-1]):return "capture"
    if label.startswith("keyboard"):return "keyboard"
    if "nomtvu" in label:return "single-vu"
    if arm.startswith("probe") or arm=="diagA":return "fence"
    if arm in ["proof","witness11"]:return "witness"
    if arm in ["play","terrain12","terrain11","release11"]:return "minimal"
    if arm in ["index","links"] or "-screen" in label:return "screen"
    return "timer"

def one(path):
    arm,label=path.parent.parts[-2:];meta=load(path)
    kind=category(arm,label,meta)
    schedule=dict(arm=arm,label=label,kind=kind,**load(path.parent/"host.json"))
    if label=="disc":return schedule
    m,t,rows=read(path.parent);s=summary(path.parent)
    key=RESULTS/"audit"/arm/(label+".json")
    if not rows:
        steps=load(path.parent/"summary.json")["n"]
        save(key,dict(kind=kind,steps=steps,workSignature=s["work"],sum=s["service"],maximum=s["maxService"],over10=s["over"],
            meanMs=s["service"]/MS/steps,moved=s["moved"],asked=s["asked"],refused=s["denied"],
            evictions=s["evicts"],late=s["late"],pending=t["pending"]!=NONE))
        return schedule
    if key.exists() and load(key).get("input")==digest(path.parent/"H6.bin.gz"):return schedule
    prep=m["prepare"];scope=rows[prep:]
    for r in rows:
        assert r["whole"]==r["service"]+r["end"]
        assert r["actors"]==568*(r["parts"]&1) and r["submitted"]==min(16,r["candidates"])
        assert (r["moved"]==0 or (not r["reason"] and abs(r["ground"]-r["actualHeight"])<=.25 and
            abs(r["nextGround"]-r["nextVisible"])<=.25))
        if r["screen"]&4:assert not r["moved"]
    limit=GAME if rows[0]["parts"] else 10.
    events=[i for i,r in enumerate(rows) if r["service"]>limit*MS or (i and r["interval"]>1.5*GAME*MS) or r["align"]>2*MS]
    ids=sorted({j for i in events for j in range(max(0,i-3),min(len(rows),i+4))})
    eventRows=[clean(rows[i]) for i in ids]
    dst=RESULTS/"contexts"/arm/(label+".json.gz");dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_bytes(gzip.compress(json.dumps(dict(ticksPerMs=MS,events=[rows[i]["i"] for i in events],rows=eventRows),
        separators=(",",":")).encode(),mtime=0))
    measure=lambda a:stats([a]) if a else None
    moving=[r for r in rows if r["moved"]]
    doc=dict(kind=kind,input=digest(path.parent/"H6.bin.gz"),controlled=measure(scope),preparation=measure(rows[:prep]),
        recorderMs=s["recordCycles"]/MS/len(rows),media=media(rows),holds=holds(rows),
        firstFlipMs=rows[0]["firstFlip"]/MS,peaks=dict(k=max(rows,key=lambda r:r["service"])["k"],
        maxAcceptedContact=max((max(abs(r["actualHeight"]-r["ground"]),abs(r["nextVisible"]-r["nextGround"])) for r in moving),default=0),
        minEye=min(r["eye"]-r["visible"] for r in rows),maxDrift=max(r["drift"] for r in rows)),
        shown=sum(not r["screen"]&1 for r in rows),lateContextSteps=[rows[i]["i"] for i in events])
    if label.startswith("long"):
        assert not doc["media"]["pending"] and doc["media"]["differentReread"]>0 and abs(s["moved"]-6464)<1e-5
    save(key,doc)
    return schedule

def paired():
    output={}
    for speed in [20,40]:
        for group,labels in [
            ("short",[f"speed{speed}-{k}_10_1_3" for k in [1,2,3]]),
            ("terrain",[f"speed{speed}-t{k}_10_1_0" for k in [1,2]]),
            ("long",[f"long{speed}-{k}_10_1_3" for k in [1,2]])]:
            if not all((RESULTS/a/name/"run.json").exists() for a in ["A","B"] for name in labels):continue
            for arm in ["A","B"]:
                parts=[];individual=[]
                for name in labels:
                    m,_,rows=read(RESULTS/arm/name);parts.append(rows[m["prepare"]:])
                    individual.append(load(RESULTS/"audit"/arm/(name+".json"))["controlled"]["stats"]["service"]["mean"])
                output[f"{group}{speed}{arm}"]=stats(parts)|dict(labels=labels,means=individual)
    save(RESULTS/"pairs.json",output)

def allocation():
    out={}
    for name in ["play","terrain12","release11","terrain11","B","sourceA","proof","probeB","index","links"]:
        maps=load(RESULTS/name/"map.json")["sizes"]
        runs={}
        for p in (RESULTS/name).glob("*/summary.json"):
            d=load(p);m=d["meta"];s=d["record"];t=d["tail"]
            process=maps["loaded"]+t["heap"]+131072
            entry={"process":process,"loaded":maps["loaded"],"heapMaximum":t["heap"],"stackAll":131072,
                "stackObserved":t["stack"],"initialHeap":m["initialHeap"],"rendererHeap":m["rendererHeap"],
                "materials":m["materialHeap"],"ready":m["readyHeap"],"afterFiles":m["logHeap"],
                "peakStep":s["highStep"],"heapAtJoin":s["joinedPeak"],"oldAndNew":s["concurrentPeak"],
                "concurrentFrames":s["concurrent"],"recordCapacity":s["capacity"],"endBreak":t["brk"],"slots":m["slots"]}
            if name in ("terrain12","terrain11"):
                entry["terrainCharge"]=maps["bss"]-m["view"]-m["pipe"]+maps["linked"]+maps["base"]+1710638+t["heap"]-m["rendererHeap"]
            runs[p.parent.name]=entry
        if runs:out[name]=dict(runs=runs,maxProcess=max(x["process"] for x in runs.values()),
            maxTerrain=max((x.get("terrainCharge",0) for x in runs.values()),default=0))
    save(RESULTS/"memory.json",out)

def main():
    report=[one(p) for p in sorted(RESULTS.glob("*/*/run.json"))]
    manual=RESULTS/"interactive-disc/session.json"
    if manual.exists():report.append(dict(arm="play",label="dvd-keyboard",kind="interactive-disc",**load(manual)["host"]))
    report.sort(key=lambda x:x["start"])
    for a,b in zip(report,report[1:]):assert a["finish"]<=b["start"],(a["label"],b["label"])
    save(RESULTS/"schedule.json",report)
    paired();allocation()
    print("Reduced",len(report),"serial launches",flush=True)
if __name__=="__main__":main()
