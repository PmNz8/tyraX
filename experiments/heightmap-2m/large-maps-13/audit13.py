"""Per-run and pooled timing, memory accounting and event contexts."""
from collections import defaultdict
from pathlib import Path
import math
import sys
from lab13 import *
import reduce12
from metrics7 import bank

MINIMAL={"minimalA","play","terrainMinA","terrainMinB"}
base_category=reduce12.category
def category(arm,label,info):
    if arm in MINIMAL and label!="disc":return "minimal"
    if arm in ("split","slopeModel","indexed","domain","domainMid","projected"):return "exploration"
    return base_category(arm,label,info)
reduce12.category=category
def clocks(groups):
    scene=next(r["parts"] for g in groups for r in g)
    limit=GAME if scene else 10.
    out={}
    for field,threshold in (("service",limit),("end",GAME),("whole",GAME),("interval",1.5*GAME)):
        series=[[r[field]/MS for r in g if field!="interval" or r["k"]>0] for g in groups]
        out[field]=reduce12.dist(series,threshold)
    periods=[[max(0,round(r["interval"]/MS/GAME)-1) for r in g if r["k"]] for g in groups]
    out["lostPeriods"]=sum(x for group in periods for x in group)
    return out
def audit(path):
    arm,label=path.parent.parts[-2:]
    if label=="disc":return
    reduce12.one(path)
    m,t,rows=read(path.parent)
    if not rows:return
    visible=[r for r in rows[m["prepare"]:] if not r["screen"]&1]
    last=rows[-1]
    cuts=[(r["k"],r["legs"]) for i,r in enumerate(rows) if i==0 or rows[i-1]["legs"]!=r["legs"]]
    periods=defaultdict(list)
    for r in visible:
        periods[r["legs"]].append(r)
    final_updates=sum(r["legs"]==7 for r in visible)
    if m["route"]>=30:
        assert final_updates>=256 and last["missing"]==0 and last["busy"]==NONE,(arm,label,cuts,last["missing"])
    entry=dict(stages=cuts,shown=len(visible),terminal=[last["px"],last["pz"],last["missing"],last["busy"]],
        peaks=dict(nodes=max(r["n"] for r in rows),wanted=max(r["count"] for r in rows),tri=max(r["tri"] for r in rows),
            slots=max(r["resident"] for r in rows),minEye=min(r["eye"]-r["visible"] for r in rows)),
        phases={},demand=dict(motion=sum(r["moved"] for r in rows),asked=sum(r["asked"] for r in rows),
            rejected=sum(r["asked"]>0 and not r["moved"] for r in visible),maxHeld=reduce12.holds(visible) if visible else []),
        full=reduce12.stats([visible]),clocks=clocks([visible]) if visible else None)
    for ph,group in periods.items():
        moving=[r for r in group if r["asked"]>.00001]
        entry["phases"][ph]=dict(n=len(group),asked=sum(r["asked"] for r in group),moved=sum(r["moved"] for r in group),
            maxSpeed=max((r["moved"]/r["dt"] for r in moving),default=0),blocked=sum(not r["moved"] for r in moving),
            drain=group[-1]["missing"],inflight=group[-1]["busy"],meanPack=sum(r["pack"]/MS for r in group)/len(group))
    save(RESULTS/"audit13"/arm/(label+".json"),entry)

def memory():
    out={}
    for arm in MINIMAL|{"B13","proof","A12","A12r"}:
        folder=RESULTS/arm
        if not (folder/"map.json").exists():continue
        sizes=load(folder/"map.json")["sizes"]
        readings={}
        for path in folder.glob("*/H6.done"):
            m,t,_=read(path.parent);s=lab12.summary(path.parent)
            peak=t["heap"];full=sizes["loaded"]+peak+131072
            entry=dict(load=sizes["loaded"],heap=peak,stack=131072,observedStack=t["stack"],process=full,
                initial=m["initialHeap"],renderer=m["rendererHeap"],ready=m["readyHeap"],oldAndNew=s["concurrentPeak"],
                concurrentFrames=s["concurrent"],peakStep=s["highStep"],joined=s["joinedPeak"],slots=m["slots"],
                recorder=s["capacity"],bss=sizes["bss"],linked=sizes["linked"],base=sizes["base"],view=m["view"],pipe=m["pipe"])
            if arm.startswith("terrainMin"):
                entry["terrain"]=sizes["bss"]-m["view"]-m["pipe"]+sizes["linked"]+sizes["base"]+1710638+peak-m["rendererHeap"]
            readings[path.parent.name]=entry
        if readings:out[arm]=dict(runs=readings,maxProcess=max(r["process"] for r in readings.values()),
            maxTerrain=max(r.get("terrain",0) for r in readings.values()))
    save(RESULTS/"memory13.json",out)

def pools():
    groups=defaultdict(list)
    for arm in ("A12","A12r","B13","terrainTimeA","terrainTimeB"):
        for p in (RESULTS/arm).glob("*/run.json"):
            name=p.parent.name;head=name.split("_")[0]
            if not any(head.endswith("-q"+str(k)) for k in (1,2,3)):continue
            groups[arm,head.rsplit("-",1)[0],name.split("_")[-1]].append(p.parent)
    out={}
    for group,paths in groups.items():
        sets=[]
        for path in sorted(paths):
            m,_,rows=read(path)
            sets.append(rows[m["prepare"]:])
        out["/".join(group)]=dict(labels=[p.name for p in sorted(paths)],all=reduce12.stats(sets),clocks=clocks(sets),
            perRun=[dict(reduce12.stats([a]),clocks=clocks([a])) for a in sets])
    save(RESULTS/"pooled13.json",out)

if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="memory":memory()
        elif job=="pools":pools()
        else:
            for path in sorted((RESULTS/job).glob("*/run.json")):audit(path)
