"""Audit route equivalence, complete re-entry chains and independent terrain evidence."""
from rollup16 import *
from metrics7 import bank
from bisect import bisect_left
import hashlib


def returns():
    rows=[];report={}
    for _,a,l in plan(("travel",)):
        m,_,rs=read(RESULTS/a/l)
        s=read_json(RESULTS/"stream13"/a/(l+".json"))
        turn=next(r["k"] for r in rs[m["prepare"]:] if r["legs"]==1)
        slots=defaultdict(list);published=defaultdict(list);requests=defaultdict(list)
        for r in rs:
            k=r["k"]
            if r["done"]!=NONE:slots[r["slot"]].append(k)
            if "active" in r:
                for page in {bank(int(key)) for key in r["active"][:,0]}:published[page].append(k)
            if "want" in r:
                for page in r["want"]:requests[page].append(k)
        def first(seq,lo,hi):
            i=bisect_left(seq,lo)
            return seq[i] if i<len(seq) and seq[i]<hi else None
        values=[]
        for page,eviction,issue,done,slot,generation in s["reread"]:
            if not eviction<turn<issue:continue
            end=first(slots[slot],done+1,len(rs)) or len(rs)
            install=rs[done]
            assert install["done"]==page and install["slot"]==slot and install["generation"]==generation
            assert rs[issue]["start"]==page and rs[eviction]["evicted"]==page
            demand=first(requests[page],eviction+1,issue+1)
            use=first(published[page],done,end)
            values.append(dict(arm=a,label=l,turn=turn,page=page,evicted=eviction,demand=demand,
                issued=issue,installed=done,slot=slot,generation=generation,
                bytes=rs[issue]["bytes"],published=use,endExclusive=end,x=install["px"],z=install["pz"]))
        assert values
        rows.extend(values)
        report[a+"/"+l]=dict(rereads=len(values),seenInCut=sum(r["published"] is not None for r in values),
            demandAndCut=sum(r["published"] is not None and r["demand"] is not None for r in values),
            lastStep=rs[-1]["k"],end=s["terminal"],installs=s["stats"].get("installs",0),
            issues=s["stats"].get("issues",0),discarded=s["stats"].get("late",0))
        print(a,l,report[a+"/"+l],flush=True)
    save_json(RESULTS/"readmission16.json",report)
    series(RESULTS/"chains16.csv",rows)


def geometry():
    combined=defaultdict(Counter)
    maxima=Counter()
    witness=Counter()
    top=Counter();entry=[]
    def suite(g,l):
        if g in ("short","dvd"):return "NW-full" if l.startswith("nw") else "short"
        if g=="edges" and l.endswith("_0"):return "NW-bare"
        if g=="state":return l.split("-")[0].split("_")[0]
        return g
    for g,a,l in jobs(QUALIFY,True):
        q=read_json(RESULTS/"quality13"/a/(l+".json"))
        t=read_json(RESULTS/"timing14"/a/(l+".json"))
        assert q["source"]==t["source"]
        kind=suite(g,l)
        part=int(l[-1])
        family="C16" if a in ("CX","C16","tripC","returnC","proofC","proofCX") else "B15"
        name=f"{family}/{kind}/{part}"
        summary=q["frames"]["shown"]
        for k in ("passed","failed","na","hits","correct"):combined[name][k]+=summary[k]
        combined[name].update(observed=q["observed"],frames=q["recorded"],runs=1,M1pass=q["M1"]["shown"]["passed"],
                              M1fail=q["M1"]["shown"]["failed"])
        for k in ("maxSeam","maxContact","maxHeightWitness"):maxima[k]=max(maxima[k],q[k])
        if g=="proof":
            witness.update(guestTriangles=q["witnessTriangles"],runs=1)
            for d in q["deep"]:
                z=d.get("topology")
                if not z:continue
                witness.update(topologyFrames=1,triangles=z["triangles"],edgePairs=z["pairs"],boundary=z["boundary"])
                for k in ("areaError","maxY"):top[k]=max(top[k],abs(z[k]))
        for z in q["entry"]:
            if z["reveal"] is None:continue
            entry.append(dict(group=g,arm=a,label=l,beginK=z["start"],originMs=z["requestMainMs"],
                 readyK=z["ready"][0] if z["ready"] else None,revealK=z["reveal"][0],
                 revealMs=z["reveal"][1]-z["requestMainMs"],firstG95=z["firstG95"][0] if z["firstG95"] else None,
                 moveK=z["accepted"][0] if z["accepted"] else None))
    pairs={}
    for key,value in combined.items():
        if not key.startswith("B15/"):continue
        new=combined.get(key.replace("B15/","C16/"))
        if new and new["runs"]==value["runs"]:
            pairs[key[4:]]={k:new[k]-value[k] for k in ("passed","failed","na","hits","correct","M1pass","M1fail")}
    save_json(RESULTS/"audit16.json",dict(groups=combined,change=pairs,geometry=maxima,proof=witness,
        topology=top,oracles={f.name:sha(f) for f in (D.parent/"large-maps-13/observe13.py",
        D.parent/"large-maps-14/qualify14.py",D.parent/"large-maps-13/stream13.py",
        D.parent/"large-maps-15/motion_dense15.py",D/"foot16.cpp",D/"geometry16.py",D/"topology16.py")}))
    series(RESULTS/"entry16.csv",entry)
    print("Continuity",maxima,witness,top,flush=True)
    print("Differences",{k:d for k,d in pairs.items() if any(d.values())},flush=True)


def startup():
    with (RESULTS/"opening16.csv").open() as f:raw=list(csv.DictReader(f))
    out=[]
    for arm in ("B15","terrainB","C16","tripB","tripC","CX","compareB"):
        for parts in (0,1,3):
            selected=[r for r in raw if r["arm"]==arm and int(r["parts"])==parts]
            if not selected:continue
            labels=sorted(set(r["label"] for r in selected))
            for l in labels:
                window=[r for r in selected if r["label"]==l and 1<=int(r["k"])<=22]
                r=max(window,key=lambda t:float(t["align"]))
                out.append({**r,"late":float(r["service"])>GAME,"lost":float(r["interval"])>1.5*GAME})
    series(RESULTS/"openingSpikes16.csv",out)


if __name__=="__main__":
    for job in sys.argv[1:] or ("returns","geometry","startup"):
        {"returns":returns,"geometry":geometry,"startup":startup}[job]()
