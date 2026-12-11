"""Aggregate actual optical movement, VRAM and minimal high-water measurements across all qualified scenarios."""
from collections import Counter
import gzip
import json
import re
from lab14 import *
import timing14

def memory():
    arms=("minimalA","play","terrainMinA","terrainMinB","finalPlay","finalBare","minHighA","minHighFinal","bareHighA","bareHighFinal")
    results={}
    for arm in arms:
        sizes=load(RESULTS/arm/"map.json")["sizes"];runs={}
        for path in sorted((RESULTS/arm).glob("*-mem_*/summary.json")):
            rec=load(path);meta,tail,stats=(rec[n] for n in ("meta","tail","record"));assert not stats["capacity"]
            peak=tail["heap"]
            value=dict(loaded=sizes["loaded"],heap=peak,stackReserved=131072,observedStack=tail["stack"],
                process=sizes["loaded"]+peak+131072,readyHeap=meta["readyHeap"],rendererHeap=meta["rendererHeap"],
                initialHeap=meta["initialHeap"],joinedPeak=stats["joinedPeak"],coexistFrames=stats["concurrent"],
                coexistPeak=stats["concurrentPeak"],peakStep=stats["highStep"],surface=meta["surface"],bss=sizes["bss"],linked=sizes["linked"])
            if arm.startswith(("terrainMin","bareHigh")) or arm=="finalBare":
                value["terrain"]=sizes["bss"]-meta["view"]-meta["pipe"]+sizes["linked"]+sizes["base"]+1710638+peak-meta["rendererHeap"]
            runs[path.parent.name]=value
        if runs:results[arm]=dict(runs=runs,maxProcess=max(r["process"] for r in runs.values()),maxTerrain=max(r.get("terrain",0) for r in runs.values()))
    for actual,extended in (("minimalA","minHighA"),("finalPlay","minHighFinal"),("terrainMinA","bareHighA"),("finalBare","bareHighFinal")):
        if actual not in results or extended not in results:continue
        # The command-only ELF has extra test code. Transfer its measured transient
        # heap to the true release layout, retaining alignment and the full stack.
        original=results[actual]
        sample=next(iter(original["runs"].values()))
        extended_runs=results[extended]["runs"].values()
        high=max(r["heap"] for r in extended_runs)
        # A different linked image can move the allocator's initial page.
        # Bound both the absolute heap and growth relative to a ready release.
        growth=max(r["heap"]-r["readyHeap"] for r in extended_runs)
        ready=max(r["readyHeap"] for r in original["runs"].values())
        original["extendedPeakHeap"]=high
        original["extendedGrowth"]=growth
        high=max(high,ready+growth)
        original["boundedProcess"]=max(original["maxProcess"],sample["loaded"]+131072+high)
        if "terrain" in sample:
            original["boundedTerrain"]=max(original["maxTerrain"],sample["terrain"]-sample["heap"]+high)
    save(RESULTS/"memory14.json",results);return results

def vram():
    values={}
    cases={"terrainA","terrainB","A13","B14","A13x","B14x","witnessA","witnessB","witnessX","live","liveX",
           "liveProof","eastReturnA","eastReturnB","minimalA","terrainMinA","terrainMinB","play",
           "finalLive","finalX","repairX","interiorA","finalPlay","finalBare","finalProof","minHighA","minHighFinal","bareHighA","bareHighFinal"}
    all_arms=cases | {p.parent.parent.name for p in RESULTS.glob("*/*/run.json") if (RESULTS/p.parent.parent.name/"build.json").exists()}
    for arm in all_arms:
        for folder in (RESULTS/arm).glob("*"):
            if not (folder/"run.json").exists():continue
            log=(folder/"guest.txt").read_text()
            peaks=list(map(int,re.findall(r"(?:vram|gs)=(\d+)",log)))
            timing=RESULTS/"timing14"/arm/(folder.name+".json")
            if timing.exists():peaks.append(load(timing)["vram"])
            elif (folder/"summary.json").exists() and load(folder/"summary.json")["record"]["capacity"]:
                _,_,rows=read(folder);peaks.extend(r["bytesGS"] for r in rows)
            assert peaks,(arm,folder)
            values[arm+"/"+folder.name]=max(peaks)
    fresh=WORK/"fresh-final-run/results/play/disc/guest.txt"
    if fresh.exists():
        values["rebuilt/play/disc"]=max(map(int,re.findall(r"(?:vram|gs)=(\d+)",fresh.read_text())))
    for path in (WORK/"fresh-final-run").glob("optical-flight*/emulog.txt"):
        samples=re.findall(r"(?:vram|gs)=(\d+)",path.read_text(errors="replace"))
        if samples:values["rebuilt/"+path.parent.name]=max(map(int,samples))
    for arm in ("live","play","A13"):
        for folder in (WORK/"fresh-final-run/results"/arm).glob("*/summary.json"):
            _,_,rows=read(folder.parent)
            if rows:values["rebuilt/"+arm+"/"+folder.parent.name]=max(r["bytesGS"] for r in rows)
    maxval=max(values.values())
    qualified={k:v for k,v in values.items() if k.split("/")[0] in cases or k.startswith("rebuilt/")}
    result=dict(maximum=maxval,qualificationMaximum=max(qualified.values()),qualificationCount=len(qualified),limit=2998272,
                count=len(values),at=[k for k,v in sorted(values.items()) if v==maxval],runs=values)
    save(RESULTS/"vram14.json",result);return result

def transitions():
    for arm in ("A13x","B14x","liveX","repairX","finalX","interiorA"):
        for name in CASES | EXTRA_CASES:
            label=name+"-q1_10_1_3";folder=RESULTS/arm/label
            if not (folder/"run.json").exists():continue
            m,t,rows=read(folder);g=[r for r in rows if not r["screen"]&1]
            tilt=-1;old=None;events=[];previous_flags=None;previous_plan=None;changes=[];run={}
            for r in g:
                p=r["pitch"];next_tilt=max(0,min(9,int((p+5)/10))) if r["model"] else 0
                if tilt>=0 and abs(p-tilt*10)<=6:next_tilt=tilt
                # These are observed player coordinates. The picker may lead by up to 0.30 s.
                h=int(r["h"]);margin=min(r["px"],r["pz"],32767-r["px"],32767-r["pz"])
                flags=(h>=64,h>=72,h>=80,margin<=1024,next_tilt>=5)
                if old is None or next_tilt!=tilt or flags!=previous_flags:
                    events.append(dict(k=r["k"],height=r["h"],pitch=p,tilt=next_tilt,pilotMargin=margin,flags=flags,n=r["n"],tri=r["tri"]))
                plan=set(map(int,r["plan"][:,0]))
                if previous_plan is not None:changes.append(len(plan^previous_plan))
                old=r;tilt=next_tilt;previous_flags=flags;previous_plan=plan
            for key in ("pitch","h","yaw","kept","tri","n","resident"):run[key]=[min(r[key] for r in g),max(r[key] for r in g)]
            run.update(events=events,planChanges=sum(bool(x) for x in changes),meanPlanSymmetricDifference=float(np.mean(changes)),
                maxPlanDifference=max(changes),stationaryOrbit=sum(not r["moved"] and r["yaw"]!=g[i-1]["yaw"] for i,r in enumerate(g) if i),
                crossed={k:sum(a["flags"][i]!=b["flags"][i] for a,b in zip(events,events[1:]))
                    for i,k in enumerate(("64m","72m","80m","1024mPilot","tilt5"))})
            save(RESULTS/"threshold-EE14"/arm/(name+".json"),run)
def operation_profiles():
    label="nw-40-profile_10_1_0";_,_,rows=read(RESULTS/"profileA"/label)
    groups={s:[] for s in timing14.STATES};prev=False
    for r in rows:
        cur=bool(r["pressure"]);s=("sustained" if prev else "enter") if cur else ("exit" if prev else "clear")
        if not r["screen"]&1:groups[s].append(r)
        prev=cur
    rec={}
    for state,g in groups.items():
        rec[state]=dict(n=len(g))
        for target,k,denom in (("orderMs","cells",MS),("indexMs","attempts",MS),("emissionMs","grids",MS),
                ("rangeVisits","changed",1),("leafVisits","edges",1),("packCalls","vertices",1)):
            rec[state][target]=float(np.mean([r[k]/denom for r in g]))
    save(RESULTS/"profile14.json",rec)
def scene_cost():
    result={}
    for pattern,left,right in (("nw-*-q1_10_1_3","B14","finalLive"),("border-q1_10_1_3","B14","finalLive"),("pad_10_1_3","B14","finalLive"),
            ("speed40-q1_10_1_3","B14","finalLive"),("north-*-q1_10_1_3","B14","finalLive"),("*-q1_10_1_3","repairX","finalX")):
        for path in (RESULTS/right).glob(pattern+"/summary.json"):
            label=path.parent.name;entry={}
            for arm in (left,right):
                _,_,rows=read(RESULTS/arm/label);g=[r for r in rows if not r["screen"]&1]
                entry[arm]=dict(n=len(g),actorMs=float(np.mean([r["actorTicks"]/MS for r in g])),serviceMs=float(np.mean([r["service"]/MS for r in g])),
                    P95=float(np.percentile([r["service"]/MS for r in g],95)),P99=float(np.percentile([r["service"]/MS for r in g],99)),
                    over=sum(r["service"]/MS>GAME for r in g),holds=sum(r["asked"]>0 and not r["moved"] for r in g),
                    corrections=sum(r["cameraRaise"]>.001 for r in g),distance=sum(r["moved"] for r in g))
            result[label]=entry
    save(RESULTS/"scene-cost14.json",result)

if __name__=="__main__":
    for job in sys.argv[1:]:{"memory":memory,"vram":vram,"threshold":transitions,"profile":operation_profiles,"scene":scene_cost}[job]()
