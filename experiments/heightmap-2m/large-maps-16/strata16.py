"""Pool actual samples (never percentiles), preserving per-run details and outliers."""
from collections import defaultdict, Counter
from rollup16 import *
import geometry16

BASE={"B15","bx15","compareB","tripB","returnB","terrainB"}
GAME16={"C16","CX","tripC","returnC"}


def summarize(strict=True):
    bands=defaultdict(list)
    counters=defaultdict(Counter)
    details={};peaks={};opening=[];reasons=[]
    def add(key,rows,keys,arm,label):
        if not rows:return
        a=np.array([[r[k] for k in keys] for r in rows],dtype=float)
        bands[key].append((keys,a))
        totals=counters[key]
        totals.update(n=len(rows),late=sum(r["service"]>MS*GAME for r in rows),
               over10=sum(r["service"]>MS*10 for r in rows),
               lost=sum(max(0,round(r["interval"]/MS/GAME)-1) for r in rows if r["k"]),
               rejected=sum(r["asked"]>0 and not r["moved"] for r in rows),
               reads=sum(r["start"]!=NONE for r in rows),metres=sum(r["moved"] for r in rows),
               evicts=sum(r["evicted"]!=NONE for r in rows))
        for field in ("service","submitted","decor","object16","expand16","submit16","test16","align"):
            if field not in keys:continue
            r=max(rows,key=lambda x:x[field])
            entry=peaks.setdefault(key,{})
            if field in entry and entry[field][field]>=r[field]:continue
            entry[field]=dict(arm=arm,label=label,k=r["k"],**{k:r[k] for k in keys},
                              px=r["px"],pz=r["pz"],h=r["h"],eye=r["eye"])
    for group,arm,label in jobs(TIMED,strict):
        p=RESULTS/arm/label
        m,t,rs=read(p)
        side=companion(p,rs)
        part=int(label[-1])
        new=arm in GAME16
        assert new==(side is not None)
        assert not new or not any(r["dropped"] or r["reduced"] for r in rs)
        identity=("C16" if new else "B15")+("-full" if part==3 else "-off" if part==1 else "-bare")
        visible=[r for r in rs[m["prepare"]:] if not r["screen"]&1]
        event=Counter(r["reason"] for r in visible if r["asked"]>0 and not r["moved"])
        if event:
            reasons.append(dict(arm=arm,label=label,histogram=event,
                                examples=[{k:r[k] for k in ("k","reason","asked","moved","px","pz","busy")}
                                    for r in visible if r["asked"]>0 and not r["moved"]][:6]))
        if label.startswith("speed") or label.startswith(("long20-q1","long40-q1","home-q")):
            for r in rs[:24]:
                opening.append(dict(arm=arm,label=label,parts=part,k=r["k"],screen=r["screen"],tri=r["tri"],
                    submitted=r["submitted"],decor=r["decor"],done=r["done"],start=r["start"],
                    **{k:r[k]/MS for k in ("service","interval","align","modelSend","objectTicks","io")}))
        if not visible:continue
        if part==3:assert all(r["actors"]==568 for r in visible)
        keys=COSTS+RESOURCES+(LEVELS+VILLAGE+["copied","copies"] if side else [])
        add(identity+"/visible",visible,keys,arm,label)
        add(identity+"/all",rs,keys,arm,label)
        route=label.split("-q")[0].split("_")[0]
        if route.startswith(("speed","nw-")) or group in ("world","travel"):
            add(identity+"/"+route,visible,keys,arm,label)
        if part==3 and new:
            changes={e[0] for e in side["switches"]}
            for name,check in [
                 ("lod",lambda r:r["k"] in changes),
                 ("steady",lambda r:not r["changes"]),
                 ("entryExit",lambda r:r["changes"] and r["k"] not in changes),
                 ("none",lambda r:not r["submitted"]),
                 ("low",lambda r:0<r["submitted"]<=16),
                 ("medium",lambda r:16<r["submitted"]<=48),
                 ("high",lambda r:48<r["submitted"]),
                 ("noNear",lambda r:not r["n0"] and r["submitted"]),
                 ("farOnly",lambda r:r["n2"] and not r["n0"]+r["n1"])]:
                add(identity+"/"+name,[r for r in visible if check(r)],keys,arm,label)
        details[arm+"/"+label]=dict(arm=arm,label=label,group=group,n=len(visible),
            parts=part,switches=len(side["switches"]) if side else 0,
            visibleSwitches=sum(1 for k,*v in side["switches"] if k>=m["prepare"] and not rs[k]["screen"]&1) if side else 0,
            dropped=sum(r["dropped"] for r in rs) if side else 0,reduced=sum(r["reduced"] for r in rs) if side else 0,
            clips=sorted({r["clip"] for r in visible}),peakH=max(r["h"] for r in visible),
            tri=max(r["tri"] for r in visible),slots=max(r["resident"] for r in visible),
            peakSubmitted=max(r["submitted"] for r in visible),peakDecor=max(r["decor"] for r in visible),
            maxDistance=max((r["farthest"] for r in visible if r["submitted"]),default=0),
            maxService=max(r["service"]/MS for r in visible))
    summary={};flat=[]
    for key,subsets in sorted(bands.items()):
        keys=subsets[0][0]
        assert all(k==keys for k,_ in subsets)
        a=np.vstack([q for k,q in subsets])
        assert len(a)==counters[key]["n"]
        for i,k in enumerate(keys):
            if k in COSTS+VILLAGE:a[:,i]/=MS
        values=np.vstack((a.mean(axis=0),np.percentile(a,[95,99],axis=0),a.max(axis=0)))
        fields={k:dict(zip(BANDS,v.tolist())) for k,v in zip(keys,values.T)}
        summary[key]=dict(counters[key],**fields)
        for k,r in fields.items():
            flat.append(dict(population=key,field=k,**counters[key],**r))
    series(RESULTS/"strata16.csv",flat)
    series(RESULTS/"opening16.csv",opening)
    save_json(RESULTS/"strata16.json",summary)
    save_json(RESULTS/"outliers16.json",dict(ticksPerMs=MS,peaks=peaks,reasons=reasons))
    save_json(RESULTS/"details16.json",details)
    print("Aggregated",len(details),"runs",len(summary),"sets",flush=True)
    for k in ("C16-full/visible","B15-full/visible","C16-full/lod","C16-full/all"):
        d=summary[k]
        print(k,d["n"],d["service"],d["late"],d["lost"],flush=True)


def spatial():
    motion={};grounding={};poses={};total=defaultdict(list)
    for name in geometry16.PAIRS:
        row=read_json(RESULTS/"motion16"/(name+".json"))
        motion[name]=dict(matched=row["matched"],maxAbsDelta=abs(row["largestDelta"][0]["delta"]),data=row["runs"])
    for name in geometry16.CORE+matrix.HIGH+matrix.EDGES+matrix.WORLD+matrix.LONG:
        arm="CX" if name in matrix.HIGH+matrix.WORLD else ("returnC" if name.endswith("-east") else ("tripC" if name.startswith("long") else "C16"))
        label=geometry16.label(name)
        src=read_json(RESULTS/"foot16"/arm/(label+".json"))
        assert src["schema"]==3
        grounding[name]=src
        poses[name]=read_json(RESULTS/"dragon14"/arm/(label+".json"))
        for k,g in poses[name].items():total[k].append(g)
    actor={}
    for k,b in total.items():
        actor[k]=dict(**{n:sum(g[n] for g in b) for n in ("poses","vertices","below","belowZero","grounded","offscreen")},
                      minClearance=min(g["minClearance"] for g in b),worstFrame=max(g["worstFrame"] for g in b))
    sums={k:sum(g[k] for g in grounding.values()) for k in
          ("poses","cuts","probes","intersections","misses","inFrameMisses","terrainOccluded","unresolved","exposed","returnVisits","switches")}
    sums.update(blocked=sum(len(g["blocked"]) for g in grounding.values()),
        maxGap=max(g["largest"] for g in grounding.values() if g["largest"] is not None),
        distinctByLOD=[len({j for g in grounding.values() for j in g["checkedSites"][i]}) for i in range(3)],
        unique=len({j for g in grounding.values() for a in g["checkedSites"] for j in a}))
    save_json(RESULTS/"spatial16.json",dict(motion=motion,foundations=sums,actor=actor,poseRuns=poses))
    print("Ground",sums,"poses",actor["all"],flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="spatial":spatial()
        elif job in ("partial","final"):summarize(job=="final")
        else:raise KeyError(job)
