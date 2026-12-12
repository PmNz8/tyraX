"""Unfiltered stage 16 populations, optical controls, scope and trip evidence."""
import csv
from collections import defaultdict, Counter
from unittest.mock import patch
import matrix16 as matrix
from stats16 import *

TIMED=("short","dvd","high","edges","state","world","travel")
QUALIFY=TIMED+("proof",)
BANDS=("mean","p95","p99","peak")


def plan(groups):
    runs=[]
    with patch.object(matrix,"use_disc",lambda candidate:None):
        for g in groups:
            with patch.object(matrix,"launch",lambda a,l:runs.append((g,a,l))):
                matrix.run(g)
    assert len({(a,l) for g,a,l in runs})==len(runs)
    return runs


def jobs(groups,strict):
    pending=[]
    for group,arm,label in plan(groups):
        p=RESULTS/arm/label
        if not (p/"host.json").is_file() or not (p/"summary.json").is_file():
            pending.append((arm,label));continue
        if read_json(p.parent/"build.json").get("settlements") and not (p/"H16.bin.gz").exists():
            pending.append((arm,label));continue
        yield group,arm,label
    if pending and strict:raise ValueError(pending)


def series(path,rows):
    keys=dict.fromkeys(k for r in rows for k in r)
    with path.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(keys),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(v,7) if isinstance(v,float) else v for k,v in row.items()})


def scan(groups=TIMED,strict=False):
    for group,a,l in jobs(groups,strict):
        t=reduce(a,l)
        show(t)


def table(strict):
    service=[];phases=[];io=[];events=[];complete={}
    for group,a,l in jobs(TIMED,strict):
        p=RESULTS/a/l
        t=reduce(a,l)
        info=read_json(p/"run.json")
        config=list(map(int,info["config"].split()))
        assert config[1]==7168 and config[2]==1 and config[-1]==0
        assert t["trace"]==sha(p/"H6.bin.gz")
        observer=RESULTS/"timing14"/a/(l+".json")
        stream=RESULTS/"stream13"/a/(l+".json")
        if not observer.exists() or not stream.exists():
            if strict:raise FileNotFoundError(observer)
            continue
        oracle,s=read_json(observer),read_json(stream)
        v=t["pop"]["visible"]
        assert oracle["source"]==t["trace"]
        for pop in ("visible","moving","series"):
            g=t["pop"][pop];x=oracle["groups"][pop]["service"]
            assert g["n"]==x["n"]
            if not g["n"]:continue
            assert g["late" if config[7] else "over10"]==x["over"] and g["lost"]==x["lost"]
            assert all(abs(g["service"][k]-x[k])<1e-8 for k in BANDS)
        if v["n"]:assert v["blocked"]==oracle["rejected"]
        allrows=t["pop"]["all"]
        assert allrows["reads"]==s["stats"].get("issues",0),(a,l,s["stats"],allrows["reads"])
        assert allrows["readBytes"]==s["bytesIssued"],(a,l,allrows["readBytes"],s["bytesIssued"])
        base=dict(group=group,arm=a,label=l,parts=config[7])
        byte=dict(**base,bytes=s["bytesIssued"],installedBytes=s["bytesInstalled"],
                  reads=allrows["reads"],installs=s["stats"].get("installs",0),
                  evictions=allrows["evicts"],lateReads=s["stats"].get("late",0),
                  invalid=s["stats"].get("invalid",0),cancel=s["stats"].get("cancel",0),
                  busyUpdates=s["stats"].get("busyFrames",0),slots=s["maxSlots"],
                  missingEnd=s["terminal"]["missing"],pendingEnd=s["terminal"]["inFlight"],
                  metres=oracle["metres"],requested=oracle["asked"],rejected=oracle["rejected"],
                  pageLBA=read_json(p/"summary.json")["meta"]["lba"])
        io.append(byte)
        for pop,z in t["pop"].items():
            if not z["n"]:continue
            key=dict(**base,population=pop,n=z["n"])
            service.append(dict(**key,**z["service"],over10=z["over10"],late=z["late"],lost=z["lost"],
                        peakK=z["peakFrame"],rejected=z["blocked"],metres=z["metres"],
                        reads=z["reads"],readBytes=z["readBytes"],evictions=z["evicts"]))
            fields=("test16 expand16 submit16 object16 objectTicks modelSend actorTicks modelRelease send drain align "
                    "choose io publish bake pack uv contact finish groups tests candidates v0 v1 v2 submitted n0 n1 n2 "
                    "tri0 tri1 tri2 decor tri rebuilt reused copies copied terrainBags objectBags seq issued inflight "
                    "resident bytesGS heap farthest").split()
            if pop in ("visible","cross","buildings","noBuildings","change","steady","all"):
                phases.append(dict(**key,**{f"{f}_{b}":z[f][b] for f in fields if f in z for b in BANDS}))
        if t["events"]:
            m,_,rows=read(p)
            for e in t["events"]:
                k=e["k"];r=rows[k]
                events.append(dict(**base,k=k,phase="preroll" if k<m["prepare"] else ("panel" if r["screen"]&1 else "visible"),
                    **{s:r[s]/MS for s in ("service","interval","align","drain","modelSend","objectTicks","io","pack")},
                    lost=max(0,round(r["interval"]/MS/GAME)-1) if k else 0,
                    **{s:r[s] for s in ("tri","decor","submitted","pressure","px","pz","busy","done")}))
        complete[a+"/"+l]=dict(**base,init=t.get("init"),switches=t.get("switches",0),directions=t.get("directions"),
            stateChanges=t.get("changes",0),reduced=t.get("reduced",0),dropped=t.get("dropped",0),
            maxStep=t.get("maxima"),trace=t["trace"])
    for file,rows in (("service",service),("phases",phases),("optical",io),("incidents",events)):
        series(RESULTS/(file+"16.csv"),rows)
    save_json(RESULTS/"qualification16.json",complete)
    print("Timed",len(complete),"incidents",len(events),"switches",sum(r["switches"] for r in complete.values()),flush=True)


def quality(strict):
    import topology16
    topology16.verify(plan(("proof",)),partial=not strict)
    rows=[];topology=[]
    for group,a,l in jobs(QUALIFY,strict):
        p=RESULTS/"quality13"/a/(l+".json")
        if not p.exists():
            if strict:raise FileNotFoundError(p)
            continue
        q=read_json(p);summary=q["frames"]["shown"]
        for r in q["deep"]:
            if "topology" in r:topology.append(dict(group=group,arm=a,label=l,k=r["k"],**r["topology"]))
        full=q["M1"]["shown"]
        item=dict(group=group,arm=a,label=l,observed=q["observed"],frames=q["recorded"],
                  passed=summary["passed"],failed=summary["failed"],na=summary["na"],streak=summary["longest"],
                  hits=summary["hits"],correct=summary["correct"],M1passed=full["passed"],M1failed=full["failed"],
                  maxContact=q["maxContact"],maxSeam=q["maxSeam"],maxHeightWitness=q["maxHeightWitness"],
                  witnessTriangles=q["witnessTriangles"])
        if summary["worst"]:
            k,h,n=summary["worst"];item.update(worstK=k,worstPct=100*h/n)
        rows.append(item)
    series(RESULTS/"geometry16.csv",rows)
    series(RESULTS/"topology16.csv",topology)
    print("Geometry",len(rows),"topology",len(topology),"nonpassing",[(r["arm"],r["label"],r["failed"]) for r in rows if r["failed"]],flush=True)


def travel():
    import results15
    results={}
    for group,a,l in jobs(("travel",),True):
        v=results15.journey(a,l)
        results[a+"/"+l]=v
        print(a,l,round(v["distance"],2),v["evictions"],v["rereads"],len(v["examples"]),
              v["rejected"],v["tailQuality"]["failed"],v["terminal"],flush=True)
    save_json(RESULTS/"journeys16.json",results)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="travel":travel()
        elif job=="scan":scan()
        elif job in ("partial","final"):
            quality(job=="final")
            table(job=="final")
        else:raise KeyError(job)
