"""Classify waits from the existing population without repeating a synchronization campaign."""
from media16 import *
from rollup16 import TIMED,series,jobs
from collections import Counter,defaultdict


def synchronized(r,q):
    # Long-travel logs retain only a subset of cuts. Never infer a cut that is absent.
    return ("active" in r and "active" in q and "plan" in r and "plan" in q and same(r,q))


def view(source,arm,label):
    p=source/arm/label
    meta,_,rr=read(p)
    side=companion(p,rr,True)
    return meta,rr,side,read_json(p/"run.json")


def hot(r):
    return r["service"]>MS*GAME or (r["k"] and r["interval"]>1.5*MS*GAME)


def one(arm,label,src,tag):
    meta,rr,side,run=view(src,arm,label)
    thresholds=defaultdict(list)
    if side:
        for k,*v in side["switches"]:thresholds[k].append(v)
    return [dict(set=tag,arm=arm,label=label,k=r["k"],parts=int(label[-1]),
                 phase="preparation" if r["k"]<meta["prepare"] else ("panel" if r["screen"]&1 else "visible"),
                 screen=r["screen"],changes=r.get("changes"),switches=len(thresholds[r["k"]]) if side else None,
                 reading=r["busy"]!=NONE or r["done"]!=NONE or r["start"]!=NONE,
                 submitted=r["submitted"],rebuilt=r["rebuilt"],terrain=r["tri"],decor=r["decor"],
                 lost=max(0,round(r["interval"]/MS/GAME)-1) if r["k"] else None,
                 previous=rr[r["k"]-1]["service"]/MS if r["k"] else None,
                 following=rr[r["k"]+1]["service"]/MS if r["k"]+1<len(rr) else None,
                 **{k:r[k]/MS for k in ["service","interval","align","drain","objectTicks","modelSend","io"]+
                       (VILLAGE if side else [])})
            for r in rr if hot(r)]


def compare(rows,check):
    tests=[];others=[];results=check/"game/results"
    for label in ("speed20-q1_10_1_3","south-40-q1_10_1_3","ne-40-q1_10_1_3","speed20-q2_10_1_3",
                  "speed40-q2_10_1_3","bob-q1_10_1_3"):
        arm="CX" if label.startswith("bob-") else "C16"
        m,original,side,run=view(RESULTS,arm,label)
        n,fresh,side2,repeat=view(results,arm,label)
        assert all(run[k]==repeat[k] for k in ("elf","profile","application","bios","config","disc","speed","cpu","gs"))
        assert len(original)==len(fresh)
        probes=[r["k"] for r in rows if r["label"]==label and r["arm"]==arm and r["phase"]=="visible"]
        if label.startswith("speed20") and 341 not in probes:probes.append(341)
        for k in probes:
            choices=[j for j in range(1,len(fresh)) if
                     all(synchronized(original[k-d],fresh[j-d]) and side["history"][k-d]==side2["history"][j-d] for d in (0,1))]
            j=min(choices,key=lambda j:abs(j-k)) if choices else None
            alignedPose=[j for j in range(1,len(fresh)) if
                         all(original[k][v]==fresh[j][v] for v in ("x","eye","z","yaw","pitch","px","pz","h"))]
            pose=min(alignedPose,key=lambda j:abs(j-k)) if alignedPose else None
            # Subtract counters before conversion or rounding. The alignment
            # call is nested in service. Keep interval and work independent.
            def trace(r):
                return {"serviceTicks":int(r["service"]), "alignTicks":int(r["align"]),
                        "outsideAlignTicks":int(r["service"])-int(r["align"]),
                        "villagesTicks":int(r["object16"]),
                        "opticalActivity":any(r[u]!=NONE for u in ("busy","done","start")),
                        "listChanges":r["changes"],"rebuiltSites":r["rebuilt"]}
            source=trace(original[k])
            target=trace(fresh[j]) if j is not None else {}
            tests.append(dict(arm=arm,label=label,k=k,sameCutPoseAndBuildings=j is not None,repeatK=j,
                         sameCameraK=pose,sameCameraService=fresh[pose]["service"]/MS if pose is not None else None,
                         first=original[k]["service"]/MS,align=original[k]["align"]/MS,
                         serviceRepeated=fresh[j]["service"]/MS if j is not None else None,
                         alignRepeated=fresh[j]["align"]/MS if j is not None else None,
                         **source,**{v+"Repeated":z for v,z in target.items()}))
        live=[r for r in fresh[n["prepare"]:] if not r["screen"]&1]
        stats=distribution(live,["service","align","object16"])
        others.append(dict(arm=arm,label=label,record=sha(results/arm/label/"run.json"),
                           trace=sha(results/arm/label/"H6.bin.gz"),disc=run["disc"],
                           count=len(live),late=stats["late"],lost=stats["lost"],
                           lateUpdates=" ".join(str(r["k"]) for r in live if hot(r)),
                           **{key+"_"+k:v for key in ("service","align","object16") for k,v in stats[key].items()}))
    series(RESULTS/"recoveredRuns16.csv",others)
    series(RESULTS/"recoveredSteps16.csv",tests)
    print("Rebuilt comparisons",tests,flush=True)


def audit(strict,check):
    rows=[]
    for group,a,l in jobs(TIMED,strict):
        if not reduce(a,l)["events"]:continue
        rows.extend(one(a,l,RESULTS,group))
    series(RESULTS/"waits16.csv",rows)
    if check:compare(rows,check)
    print("Timing incidents",len(rows),Counter((r["arm"],r["phase"]) for r in rows),flush=True)


if __name__=="__main__":
    audit("--partial" not in sys.argv,next((Path(a[7:]) for a in sys.argv[1:] if a.startswith("repeat=")),None))
