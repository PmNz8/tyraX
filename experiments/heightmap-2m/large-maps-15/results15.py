"""Reduce real populations, absolute memory ledgers, optical transfers and per-journey readmission."""
from collections import Counter
import csv
import gzip
import json
import re
from lab15 import *
import decision14
import timing14
import extra14
import stream13
from metrics7 import bank

def memory():
    arms=("minA","minB","bareA","bareAI","bareB","minAX","minBX","bareAX","bareBX")
    metrics={}
    for arm in arms:
        sizes=load(RESULTS/arm/"map.json")["sizes"];runs={}
        for p in (RESULTS/arm).glob("*-mem_*/summary.json"):
            rec=load(p);meta,tail,stats=(rec[n] for n in ("meta","tail","record"));assert not stats["capacity"]
            peak=tail["heap"]
            value=dict(loaded=sizes["loaded"],heap=peak,stackReserved=131072,observedStack=tail["stack"],
                process=sizes["loaded"]+peak+131072,readyHeap=meta["readyHeap"],rendererHeap=meta["rendererHeap"],
                initialHeap=meta["initialHeap"],joinedPeak=stats["joinedPeak"],coexistFrames=stats["concurrent"],
                coexistPeak=stats["concurrentPeak"],peakStep=stats["highStep"],surface=meta["surface"],bss=sizes["bss"],linked=sizes["linked"],base=sizes["base"])
            if arm.startswith("bare"):
                value["terrain"]=sizes["bss"]-meta["view"]-meta["pipe"]+sizes["linked"]+sizes["base"]+1710638+peak-meta["rendererHeap"]
            runs[p.parent.name]=value
        if not runs:raise ValueError(arm)
        metrics[arm]=dict(runs=runs,maxProcess=max(r["process"] for r in runs.values()),maxTerrain=max(r.get("terrain",0) for r in runs.values()))
    for normal,extended in (("minA","minAX"),("minB","minBX"),("bareAI","bareAX"),("bareB","bareBX")):
        main=metrics[normal];spec=next(iter(main["runs"].values()));ext=metrics[extended]["runs"].values()
        heap=max(max(q["heap"] for q in ext),max(q["readyHeap"] for q in main["runs"].values())+max(q["heap"]-q["readyHeap"] for q in ext))
        main["boundedProcess"]=max(main["maxProcess"],spec["loaded"]+131072+heap)
        if "terrain" in spec: main["boundedTerrain"]=max(main["maxTerrain"],spec["terrain"]-spec["heap"]+heap)
    save(RESULTS/"memory15.json",metrics)
    vram={}
    for p in RESULTS.glob("*/*/guest.txt"):
        if not (p.parent/"run.json").exists():continue
        arm,l=p.parent.parts[-2:]
        values=list(map(int,re.findall(r"(?:vram|gs)=(\d+)",p.read_text(errors="replace"))))
        rec=RESULTS/"timing14"/arm/(l+".json")
        if rec.exists():values.append(load(rec)["vram"])
        if values:vram[arm+"/"+l]=max(values)
    pad=RESULTS/"standalone/emulog.txt"
    if pad.exists():vram["standalone/flight"]=max(map(int,re.findall(r"(?:vram|gs)=(\d+)",pad.read_text(errors="replace"))))
    save(RESULTS/"vram15.json",dict(maximum=max(vram.values()),runs=vram))

def journeys():
    data={}
    for a,l in ((a,f"long{v}-q1_10_1_3") for a in ("tripA","tripB") for v in (20,40)):
        data[a+"/"+l]=journey(a,l)
    for a in ("returnA","returnB"):
        l="long40-east_10_1_3";data[a+"/"+l]=journey(a,l);extra14.edge(a)
    save(RESULTS/"journeys15.json",data)

def journey(a,l):
    m,_,rs=read(RESULTS/a/l);g=rs[m["prepare"]:]
    s=stream13.audit(a,l);qual=load(RESULTS/"quality13"/a/(l+".json"))
    turn=next(r["k"] for r in g if r["legs"]==1);back=[e for e in s["reread"] if e[1]<turn<e[2]]
    transfers=[]
    for page,eviction,issue,done,slot,generation in back:
        end=next((r["k"] for r in rs[done+1:] if r["done"]!=NONE and r["slot"]==slot),len(rs))
        published=next((r["k"] for r in rs[done:end] if "active" in r and any(bank(int(k))==page for k in r["active"][:,0])),None)
        if published is not None:
            demand=next((r["k"] for r in rs[eviction+1:issue+1] if "want" in r and page in r["want"]),None)
            transfers.append(dict(page=page,eviction=eviction,firstObservedDemand=demand,issued=issue,installed=done,firstObservedPublication=published,
                              slot=slot,generation=generation,bytes=rs[issue]["bytes"],xAtInstall=rs[done]["px"],zAtInstall=rs[done]["pz"],
                              endExclusive=end))
    transfers.sort(key=lambda t:(l.startswith("long40-east") and t["xAtInstall"]<32128.,t["firstObservedDemand"] is None,t["issued"]))
    withDemand=next((t for t in transfers if t["firstObservedDemand"] is not None),None)
    transfers=transfers[:8]
    if withDemand is not None and withDemand not in transfers:transfers.append(withDemand)
    visible=[r for r in g if not r["screen"]&1];speeds=[r["moved"]/r["dt"] for r in visible if r["moved"] and r["dt"]]
    final=g[-256:]
    assert len(final)==256 and all(not r["moved"] and "active" in r for r in final)
    rays={r["k"]:r for r in json.loads(gzip.decompress((RESULTS/"rays"/a/(l+".json.gz")).read_bytes()))}
    tail=__import__("observe13").summarize([rays[r["k"]] for r in final])
    windows={}
    first=max(visible,key=lambda r:r["service"])["k"]
    for k in {turn,first,transfers[0]["installed"] if transfers else turn}:
        windows[k]=[{v:r[v] for v in ("k","px","pz","tri","legs","resident","busy","done","pressure","screen","service","interval")}|{"cutRecorded":"active" in r}
                      for r in rs[max(0,k-8):k+9]]
    return dict(frames=len(rs),geometry=qual["observed"],distance=sum(r["moved"] for r in visible),speedMedian=float(np.median(speeds)),
           speedMax=max(speeds),rejected=sum(r["asked"]>0 and not r["moved"] for r in visible),evictions=sum(r["evicted"]!=NONE for r in rs),
           rereads=len(back),examples=transfers,terminal=s["terminal"],bytes=s["bytesIssued"],installs=s["stats"].get("installs",0),
           stale=s["stats"].get("late",0),tail=[final[0]["k"],final[-1]["k"]],tailQuality=tail,windows=windows)

def qualifications():
    result={}
    for i,full in enumerate(("A14","B15")):
        terr=("terrainA","terrainB")[i]
        sites=[f"{s['name']}-{s['speed']}-q1_10_1_3" for s in base.sites[:8]]
        groups={"boundaries":[(full,l) for l in sites],
                "high":[(("bx15" if i else ("A14x" if s in prior.CASES or s=="interiorband" else "ax15")),s+"-q1_10_1_3") for s in CASES],
                "regular":[(full,f"speed{v}-q{r}_10_1_3") for r in (1,2) for v in (20,40)],
                "NW":[(terr,f"nw-{v}-q{r}_10_1_0") for r in (1,2) for v in (20,40)],
                "east":[(full,"border-q1_10_1_3")]}
        for k,runs in groups.items():
            items=[decision14.quality(a,l) for a,l in runs]
            result[full+"/"+k]=dict(geometry=decision14.combined(items),M1=decision14.combined([x["M1"] for x in items]),
                                      samples=dict(zip((a+"/"+l for a,l in runs),items)))
    save(RESULTS/"qualification15.json",result)

def campaign():
    keys="n mean median p95 p99 peak over share streak lost".split()
    with (RESULTS/"populations15.csv").open("w",encoding="utf-8",newline="") as file:
        w=csv.writer(file,lineterminator="\n");w.writerow(["arm","run","population","limit_ms",*keys])
        for p in sorted((RESULTS/"timing14").glob("*/*.json")):
            r=load(p)
            for k,v in r["groups"].items():w.writerow([r["arm"],r["label"],k,r["limit"],*[v["service"].get(x) for x in keys]])
    rows=[]
    for p in sorted((RESULTS/"timing14").glob("*/*.json")):
        a,l=p.parent.name,p.stem
        s=RESULTS/"stream13"/a/(l+".json")
        t=load(p);g=t["groups"]["visible"]["service"];stream=load(s) if s.exists() else {}
        rec=dict(arm=a,label=l,steps=t["groups"]["series"]["service"]["n"],visible=g,metres=t["metres"],asked=t["asked"],
                 rejected=t["rejected"],prep=t["groups"]["preparation"]["service"],panel=t["groups"]["panel"]["service"],
                 vram=t["vram"],nodes=t["nodes"],tri=t["tri"],pages=t["pages"],bytes=stream.get("bytesIssued"),installed=stream.get("bytesInstalled"),
                 starts=stream.get("stats",{}).get("issues"),stale=stream.get("stats",{}).get("late",0),terminal=t["terminal"])
        rows.append(rec)
    save(RESULTS/"campaign15.json",rows)
if __name__=="__main__":
    for job in sys.argv[1:]:{"memory":memory,"journeys":journeys,"quality":qualifications,"campaign":campaign}[job]()
