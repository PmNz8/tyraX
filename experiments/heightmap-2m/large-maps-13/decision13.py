"""Report recurring workload misses at matched poses separately from isolated long FINISH waits."""
from collections import Counter
import itertools
from lab13 import *

def overlap(first,second,limit):
    sets=[]
    for arm,label in (first,second):
        m,_,rows=read(RESULTS/arm/label)
        g=[r for r in rows[m["prepare"]:] if not r["screen"]&1]
        sets.append(g)
    marks=[];over=Counter();worst=None
    for a,b in zip(*sets):
        same=all(abs(a[k]-b[k])<.0001 for k in ("px","pz","yaw","pitch","h"))
        slow=a["service"]/MS>limit and b["service"]/MS>limit
        ordinary=a["align"]/MS<=.25 and b["align"]/MS<=.25
        if same:over["samePose"]+=1
        if same and slow:over["bothOver"]+=1
        if same and slow and ordinary:
            over["bothOverWithAlignAtMostQuarterMs"]+=1
            if worst is None or min(a["service"],b["service"])/MS>worst["lowerService"]:
                worst=dict(first=a["k"],second=b["k"],lowerService=min(a["service"],b["service"])/MS,
                    times=[a["service"]/MS,b["service"]/MS],pack=[a["pack"]/MS,b["pack"]/MS],
                    pos=[a["px"],a["pz"]],triangles=[a["tri"],b["tri"]],phases=[a["legs"],b["legs"]])
        marks.append(bool(same and slow and ordinary))
    over["longestBothOrdinary"]=max((len(list(v)) for flag,v in itertools.groupby(marks) if flag),default=0)
    return dict(counts=dict(over),worst=worst)

def returns(label):
    m,_,rows=read(RESULTS/"B13"/label)
    s=load(RESULTS/"stream13/B13"/(label+".json"))
    turn=next(r["k"] for r in rows if r["legs"]==1)
    examples=[x for x in s["reread"] if x[1]<turn<=x[2]]
    return dict(turn=turn,distinct=len({v[0] for v in examples}),examples=examples[:8],
        evictions=sum(r["evicted"]!=NONE for r in rows),metres=sum(r["moved"] for r in rows),terminal=s["terminal"])

def decide():
    q=load(RESULTS/"qualification13.json");hard=load(RESULTS/"hardest.json");pools=load(RESULTS/"pooled13.json")
    mem=load(RESULTS/"memory13.json")
    edges=list(q["edges"].values())
    shown=sum(v["B13"]["shown"] for v in edges);passed=sum(v["B13"]["passes"] for v in edges)
    repeated={}
    for speed in (20,40):
        key=hard["terrain"]["name"]+"-"+str(speed)
        for arm in ("terrainTimeA","terrainTimeB"):
            repeated[f"{arm}/{speed}"]=overlap((arm,key+"-q1_10_1_0"),(arm,key+"-q2_10_1_0"),10.)
    for group in ("side","corner"):
        key=hard[group]["label"]
        repeated["B13/"+group]=overlap(("B13",key),("B13",key.replace("-q1_","-q2_")),GAME)
    costs={}
    for v in (20,40):
        a=pools[f"A12/speed{v}/3"];b=pools[f"B13/speed{v}/3"]
        costs[v]=dict(control=[x["stats"]["service"]["mean"] for x in a["perRun"]],
            candidate=[x["stats"]["service"]["mean"] for x in b["perRun"]],
            phasesUs={k:1000*(b["all"]["stats"][k]["mean"]-a["all"]["stats"][k]["mean"])
                      for k in ("choose","io","publish","bake","pack","send","drain","align","end","service")},
            lostA=a["all"]["lost"],lostB=b["all"]["lost"])
    support=q["scene"]["placements"]
    history=load(RESULTS/"historical13.json")
    historical_misses={name:v["quality"]["B13"]["failed"] for name,v in history.items()
        if not name.startswith(("fault","pressure","border")) and v["quality"]["B13"]["failed"]}
    peak_vram=max(v["B13"]["peakVram"] for v in edges)
    problems=[]
    if passed<shown:problems.append("unqualified visible boundary updates")
    if historical_misses:problems.append("visible misses on historical non-fault scenarios")
    if any(v["B13"]["rejected"] for v in edges):problems.append("rejected normal travel commands")
    if any(v["B13"]["tri"]>7168 or v["B13"]["nodes"]>192 or v["B13"]["pages"]>51 for v in edges):
        problems.append("geometry or page cap")
    if peak_vram>2998272:problems.append("GS memory cap")
    for group in [q["original"]["B13"],*[r["B13"] for r in q["repeats"].values()],*[r["terrainTimeB"] for r in q["terrain"].values()]]:
        if group["passes"]!=group["shown"]:problems.append("visible misses in additional qualification")
    if any(v["counts"].get("bothOverWithAlignAtMostQuarterMs",0) for k,v in repeated.items() if not k.startswith("terrainTimeA/")):
        problems.append("repeated service overruns at the same pose with short align waits")
    if mem["play"]["maxProcess"]>6340608 or mem["terrainMinB"]["maxTerrain"]>4499327:problems.append("minimal memory cap")
    if q["scene"]["clipped"] or any(v["exposedPoints"] or v["selectionErrors"] for v in support.values()):problems.append("scene or contact")
    result=dict(outcome="B" if problems else "A",issues=sorted(set(problems)),candidateG95=[passed,shown],
        controlG95=[sum(v["A12r"]["passes"] for v in edges),sum(v["A12r"]["shown"] for v in edges)],
        empty=sum(v["B13"]["na"] for v in edges),last256Misses=sum(v["B13"]["last256"]["failed"] for v in edges),
        repeatChecks=repeated,interior=costs,returns={k:returns(f"long{k}-q1_10_1_3") for k in (20,40)},
        process=[mem["minimalA"]["maxProcess"],mem["play"]["maxProcess"],6340608],
        terrain=[mem["terrainMinA"]["maxTerrain"],mem["terrainMinB"]["maxTerrain"],4499327],
        vram=peak_vram,historicalMisses=historical_misses,native=q["native"],
        scene=dict(clipped=q["scene"]["clipped"],clearance=q["scene"]["clearance"],foot=q["scene"]["foot"],
            foundationPoints=sum(v["footprintSamples"] for v in support.values()),
            exposed=sum(v["exposedPoints"] for v in support.values())))
    save(RESULTS/"decision13.json",result)
    print("Qualification",result["outcome"],result["issues"],result["candidateG95"],flush=True)
if __name__=="__main__":decide()
