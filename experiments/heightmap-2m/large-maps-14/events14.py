"""Context for optical transfers, controller admission, actual model workload and GS stalls."""
from collections import defaultdict,deque
from functools import lru_cache
import gzip
import json
from lab14 import *
import timing14

def overhead():
    pair=[("A13","border-pre_10_1_3"),("A13x","border-overhead_10_1_3")]
    sets=[];reports={}
    for arm,label in pair:
        m,_,rows=read(RESULTS/arm/label)
        g=[r for r in rows if not r["screen"]&1];sets.append(g)
        reports[arm]=dict(elf=load(RESULTS/arm/"build.json")["elf"],steps=len(g),service=timing14.stats(g,"service",GAME),
            controlMs=float(np.mean([r["control"]/MS for r in g])),firstVisible=g[0]["k"])
    match=sum(np.array_equal(a["active"],b["active"]) and a["tri"]==b["tri"] and all(a[k]==b[k] for k in ("px","pz","yaw","pitch","eye"))
              for a,b in zip(*sets))
    save(RESULTS/"overhead14.json",dict(builds=reports,identicalWorld=match,paired=min(map(len,sets))))
def journeys():
    import stream13
    out={}
    for arm in ("A13","B14","eastReturnA","eastReturnB"):
        for p in (RESULTS/arm).glob("long*-*_10_1_3/summary.json"):
            name=p.parent.name;m,t,rs=read(p.parent);g=rs[m["prepare"]:]
            st=stream13.audit(arm,name);q=load(RESULTS/"quality13"/arm/(name+".json"))
            turn=next(r["k"] for r in g if r["legs"]==1)
            back=[v for v in st["reread"] if v[1]<turn<v[2]]
            events={"turn":turn,"installation":next(r["k"] for r in g if r["done"]!=NONE),
                    "maxVisibleService":max((r for r in g if not r["screen"]&1),key=lambda r:r["service"])["k"]}
            pressure=next((r for r in g if r["pressure"]),None)
            if pressure:events["pressure"]=pressure["k"]
            windows={}
            for key,idx in events.items():
                windows[key]=[{k:r[k] for k in ("k","px","pz","legs","resident","start","done","evicted","pressure","tri","kept","moved","service","pack","align","missing")}
                    | {"cutRecorded":"active" in r} for r in rs[max(0,idx-5):idx+6]]
            landing=[r["moved"]/r["dt"] for r in g if r["moved"] and r["dt"]>0]
            entry=dict(updates=len(rs),visible=sum(not r["screen"]&1 for r in g),geometrySample=q["observed"],
                actualSpeedMedian=float(np.median(landing)),maxSpeed=max(landing),distance=sum(r["moved"] for r in g),lastTrip=g[-1]["trip"],
                holds=sum(r["asked"]>0 and not r["moved"] for r in g if not r["screen"]&1),evictions=sum(r["evicted"]!=NONE for r in rs),
                terminal=st["terminal"],turn=turn,distinctReturnIDs=len({v[0] for v in back}),examples=back[:12],bytes=st["bytesIssued"],
                installs=st["stats"].get("installs",0),stale=st["stats"].get("late",0),windows=windows)
            assert abs(entry["distance"]-6464)<.05 and back and not st["terminal"]["missing"] and not st["terminal"]["inFlight"],(arm,name,entry["distance"],entry["terminal"])
            out[arm+"/"+name]=entry
    save(RESULTS/"journeys14.json",out)
def scene():
    out={}
    for arm in ("A13","B14","B14x","finalLive","finalX","repairX"):
        for path in (RESULTS/arm).glob("*/summary.json"):
            label=path.parent.name;cfg=load(path.parent/"run.json")["config"].split()
            if int(cfg[7])!=3 or int(cfg[9]):continue
            m,t,rs=read(path.parent);g=[r for r in rs[m["prepare"]:] if not r["screen"]&1]
            if not g:continue
            facings=[r["heading"]-r["yaw"] for r in g];has=[r for r in g if r["submitted"]]
            entry=dict(frames=len(g),actorTriangles=[min(r["actors"] for r in g),max(r["actors"] for r in g)],
                clips=sorted({r["clip"] for r in g}),buildings=max(r["submitted"] for r in g),inRadius=max(r["nearby"] for r in g),
                farthest=max((r["farthest"] for r in has),default=0),minPitch=min(r["pitch"] for r in g),maxPitch=max(r["pitch"] for r in g),
                orbitDegrees=[min(facings),max(facings)],textureBytes=max(r["bytesGS"] for r in g))
            assert entry["actorTriangles"]==[568,568] and entry["buildings"]<=16 and entry["farthest"]<=170.01, (arm,label,entry)
            out[arm+"/"+label]=entry
    save(RESULTS/"scene14.json",out)

def gs():
    data={};worst={}
    for arm in ("A13","B14","terrainA","terrainB","A13x","B14x","finalLive","finalX","repairX","interiorA","eastReturnA","eastReturnB"):
        for p in (RESULTS/"contexts14"/arm).glob("*.json.gz"):
            label=p.name[:-8]
            if label.endswith("_1006"):continue
            path=RESULTS/arm/label;groups=defaultdict(list)
            traces=json.loads(gzip.decompress(p.read_bytes()))
            events=[]
            for ev in traces:
                r=next(r for r in ev["frames"] if r["k"]==ev["k"])
                if r["align"]>2:events.append((r,ev))
            if events:
                _,_,rows=read(path);jumps=[r["k"] for r in rows if r["jump"] and r["k"]]
            for r,ev in events:
                k=r["k"];latest=max((j for j in jumps if j<=k),default=0)
                stage=("firstUpdate" if not k else "preparation" if ev["section"]=="preparation" else
                       ("relocationPanel" if latest else "initialPanel") if r["screen"]&1 else
                       "visibleMovement" if rows[k]["moved"] else "visibleStationary")
                r=dict(r,phase=stage,lastRelocation=latest or None)
                groups[stage].append((r,ev))
            for stage,events in groups.items():
                r,ev=max(events,key=lambda e:e[0]["align"])
                data[arm+"/"+label+"/"+stage]=dict(count=len(events),peak=r)
                key=arm+"/"+stage
                if key not in worst or r["align"]>worst[key]["peak"]["align"]:worst[key]=dict(label=label,peak=r,context=ev["frames"])
    for key,record in worst.items():
        arm=key.split("/")[0];label=record["label"];p=record["peak"]
        peer={"B14":"A13","terrainB":"terrainA","finalLive":"B14","B14x":"A13x","finalX":"repairX","repairX":"B14x","eastReturnB":"eastReturnA"}.get(arm)
        repeat=label.replace("-q1_","-q2_") if "-q1_" in label else label.replace("-q2_","-q1_")
        for field,target,trial in (("matchedControl",peer,label),("matchedRepeat",arm,repeat)):
            if not target or (target,trial)==(arm,label):continue
            folder=RESULTS/target/trial
            if not (folder/"H6.bin.gz").exists():continue
            _,_,rs=read(folder)
            hits=[r for r in rs if r["legs"]==p["legs"] and all(abs(r[k]-p[k])<=.0001 for k in ("x","z","eye","yaw","pitch","h"))]
            record[field]=None
            if hits:
                r=min(hits,key=lambda r:abs(r["k"]-p["k"]))
                record[field]=dict(arm=target,label=trial)|{k:r[k] for k in ("k","tri","done","legs","screen")}|{k:r[k]/MS for k in ("align","pack","service")}
    save(RESULTS/"gs-events14.json",dict(thresholdMs=2,perRun=data,worst=worst))
def schedule():
    events=[];incomplete=[]
    for root in (WORK,WORK/"fresh-final-run"):
        for p in (root/"runs").glob("*/*/emulog.txt"):
            arm,label=p.parent.parts[-2:];meta=root/"results"/arm/label/"host.json"
            if not meta.exists():incomplete.append(str(p.relative_to(WORK)));continue
            h=load(meta);r=load(meta.parent/"run.json")
            events.append(dict(job=("fresh/" if root!=WORK else "")+arm+"/"+label,start=h["start"],finish=h["finish"],profile=r["profile"],disc=r["disc"]))
    for p in (WORK/"fresh-final-run/results").glob("optical-flight.json"):
        rec=load(p);events.append(dict(job="fresh/ordinary-controller",start=rec["start"],finish=rec["finish"],profile=rec["profile"],disc=rec["disc"]))
    events.sort(key=lambda e:e["start"])
    overlap=[(a["job"],b["job"]) for a,b in zip(events,events[1:]) if b["start"]<a["finish"]]
    assert not overlap,overlap
    save(RESULTS/"schedule14.json",dict(count=len(events),overlaps=overlap,incomplete=incomplete,events=events))
if __name__=="__main__":
    for job in sys.argv[1:]:{"overhead":overhead,"journeys":journeys,"scene":scene,"gs":gs,"schedule":schedule}[job]()
