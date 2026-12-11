"""Compile human-scale cross-run tables from the raw ray, cycle, DVD and memory receipts."""
from pathlib import Path
import csv
import gzip
import json
from lab13 import *
import pairs12
import entrycost13
from functools import lru_cache

@lru_cache(maxsize=1)
def entry_costs():
    return load(RESULTS/"entry-costs13.json")

def result(arm,label):
    directory=RESULTS/arm/label
    q=load(RESULTS/"quality13"/arm/(label+".json"))
    au=load(RESULTS/"audit"/arm/(label+".json"))
    al=load(RESULTS/"audit13"/arm/(label+".json"))
    st=load(RESULTS/"stream13"/arm/(label+".json")) if (RESULTS/"stream13"/arm/(label+".json")).is_file() else {}
    timing=al["clocks"]["service"]
    g=q["frames"]["shown"];m=q["M1"]["shown"]
    return dict(arm=arm,label=label,shown=g["passed"]+g["failed"],passes=g["passed"],na=g["na"],worst=g["worst"],streak=g["longest"],
        last256=q["frames"]["last256"],fullPhase=m["passed"],fullPhaseWorst=m["worst"],entry=q["entry"],maxSeam=q["maxSeam"],
        time=timing,lost=al["clocks"]["lostPeriods"],nodes=al["peaks"]["nodes"],tri=al["peaks"]["tri"],pages=al["peaks"]["slots"],
        visibleWork=entry_costs()[arm+"/"+label]["work"],
        reads=st.get("stats",{}).get("issues",0),bytes=st.get("bytesIssued"),terminus=al["terminal"],reread=au["media"]["differentReread"],
        rejected=al["demand"]["rejected"],metres=al["demand"]["motion"],peakVram=al["full"]["work"]["bytesGS"]["max"],
        siteDrawsMax=al["full"]["work"]["submitted"]["max"],actors=al["full"]["work"]["actors"]["max"])

def output():
    if not (RESULTS/"entry-costs13.json").exists():entrycost13.main()
    schedule=[]
    first=RESULTS/"reproduction/first-schedule.json"
    if first.exists():schedule.extend(load(first))
    for root,role in ((RESULTS,"qualification"),(WORK/"replay-run/results","fresh")):
        for path in root.glob("*/*/host.json"):
            host=load(path)
            schedule.append(dict(run=role+"/"+path.parent.relative_to(root).as_posix(),start=host["start"],finish=host["finish"]))
    flight=load(WORK/"replay-run/results/optical-flight.json")
    schedule.append(dict(run="fresh/normal-pad-flight",start=flight["start"],finish=flight["finish"]))
    schedule.sort(key=lambda run:run["start"])
    assert all(prev["finish"]<=run["start"] for prev,run in zip(schedule,schedule[1:]))
    save(RESULTS/"schedule13.json",dict(serial=True,count=len(schedule),runs=schedule))
    edge={}
    for site in sites[:8]:
        label=f"{site['name']}-{site['speed']}-q1_10_1_3"
        edge[site["name"]]={a:result(a,label) for a in ("A12r","B13")}
    original={a:result(a,"border-qf_10_1_3") for a in ("A12","B13")}
    hard=load(RESULTS/"hardest.json")
    repeats={c:{a:result(a,hard[c]["label"].replace("-q1_","-q2_")) for a in ("A12r","B13")} for c in ("side","corner")}
    pure={}
    for speed in (20,40):
        for rep in (1,2):
            label=f"{hard['terrain']['name']}-{speed}-q{rep}_10_1_0"
            pure[label]={a:result(a,label) for a in ("terrainTimeA","terrainTimeB")}
    history={}
    for p in (RESULTS/"A12").glob("*/summary.json"):
        label=p.parent.name
        if not (RESULTS/"quality13/B13"/(label+".json")).exists():continue
        quality={a:load(RESULTS/"quality13"/a/(label+".json")) for a in ("A12","B13")}
        c=pairs12.compare("A12","B13",label)
        history[label]=dict(quality={a:{k:q["frames"]["shown"][k] for k in ("passed","failed","na","worst")} for a,q in quality.items()},
            controlled=c["controlled"],preparation=c["warmup"],dense={a:q["recorded"]==q["observed"] for a,q in quality.items()})
    extension=pairs12.compare("A12","A12r","speed40-check_10_1_3")
    save(RESULTS/"historical13.json",history)
    save(RESULTS/"extension13.json",extension)
    witnesses={p.stem:load(p) for p in (RESULTS/"quality13/proof").glob("*.json")}
    actors={p.stem:load(p) for p in (RESULTS/"camera/B13").glob("*.json")}
    supports={}
    for p in (RESULTS/"placement/B13").glob("*.json"):
        item=load(p)
        supports[p.stem]={k:item.get(k) for k in ("frames","selectionErrors","footprintSamples","exposedPoints","reentries","visible")}
    out=dict(original=original,edges=edge,repeats=repeats,terrain=pure,
        native=dict(highResolutionSteps=sum(len(q["deep"]) for q in witnesses.values()),
            steps=sum(sum("topology" in v for v in q["deep"]) for q in witnesses.values()),
            triangles=sum(q["witnessTriangles"] for q in witnesses.values()),
            height=max(q["maxHeightWitness"] for q in witnesses.values()),seam=max(q["maxSeam"] for q in witnesses.values()),
            contact=max(q["maxContact"] for q in witnesses.values())),
        scene=dict(clipped=sum(v["withinPad"] for v in actors.values()),
            clearance=min(v["minFlyingClearance"] for v in actors.values() if v["minFlyingClearance"] is not None),
            foot=max(v["maxFootError"] for v in actors.values()),placements=supports),
        builds={a:load(WORK/"builds"/a/"build.json")["elf"] for a in ("A12","A12r","B13","proof","play","terrainTimeA","terrainTimeB","minimalA","terrainMinA","terrainMinB")},
        iso=load(WORK/"candidate.json")["sha256"],profile=load(RESULTS/"play/disc/run.json")["profile"])
    save(RESULTS/"qualification13.json",out)
    with (RESULTS/"edges.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow("site arm passed scored empty longestBelow phasePassed meanMs medianMs p95Ms p99Ms maxMs overBudget longestOver lostPeriods nodes triangles slots opticalReads opticalBytes rejected movementMetres meanTriangles meanVifSubmissions maxVifSubmissions meanTerrainBags".split())
        for name,group in {"border-q":original,**edge}.items():
            for arm,x in group.items():
                t=x["time"]
                writer.writerow([name,arm,x["passes"],x["shown"],x["na"],x["streak"],x["fullPhase"],*[t[k] for k in ("mean","median","p95","p99","maximum","over","streak")],
                    x["lost"],x["nodes"],x["tri"],x["pages"],x["reads"],x["bytes"],x["rejected"],x["metres"],x["visibleWork"]["tri"]["mean"],
                    x["visibleWork"]["seq"]["mean"],x["visibleWork"]["seq"]["maximum"],x["visibleWork"]["terrainBags"]["mean"]])
if __name__=="__main__":output()
