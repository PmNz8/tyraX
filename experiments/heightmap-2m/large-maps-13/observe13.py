"""Independently score every recorded cut. Exact stationary duplicates share ray work only."""
from collections import Counter
from functools import lru_cache
import gzip
import json
import math
import sys
from lab13 import *
from quality7 import q
from metrics7 import bank
from entry11 import check_latch

def score(sim,r,n,diagnose):
    pose=tuple(r[k] for k in "x z eye h yaw pitch vx vz".split())+("",)
    summary,_,img=sim.obs.assess(sim.draw,pose,4096,sim.domain,sim.media.cache,n)
    ref=img["reference"]; hit=img["hit"]
    bins=np.asarray(q.CFG["visible"]["maxStepByDistance"])
    limit=bins[np.searchsorted(bins[:,0],ref),1]
    fits=(abs(img["step"])<=limit)&(img["step"]!=0)
    geom=hit&fits&img["available"]&img["shown"]&(img["vertical"]<=np.maximum(.25,.008*ref))
    credit=img["credit"]
    assert not (credit&~geom).any()
    miss=hit&~geom
    missing=miss&~img["available"]
    supply=[]
    if diagnose and missing.any():
        x,z=np.clip(sim.obs.last[0][missing,4:6].astype("i4").T,0,32767)
        l=(np.log2(limit[missing]).astype("i4")-1).clip(0,6)
        values,counts=np.unique((l<<24)|((x//128)<<12)|(z//128),return_counts=True)
        supply=list(zip(values.tolist(),counts.tolist()))
    budget=np.zeros_like(hit)
    if r["pressure"] and miss.any():
        full=sim.full[:sim.lib.uncut(sim.full.ctypes.data)]
        _,_,image=sim.obs.assess(full,pose,4096,sim.domain,sim.media.cache,n)
        budget=miss&~missing&image["credit"]
    other=miss&~missing&~budget
    lod=other&(abs(img["step"])>limit)
    phase=other&~lod&(img["step"]<0)
    causes=[int(m.sum()) for m in (missing,lod,budget,phase,other&~lod&~phase)]
    assert sum(causes)==int(hit.sum()-geom.sum())
    return dict(hits=int(hit.sum()),good=int(geom.sum()),full=int(credit.sum()),causes=causes,
        seam=float(summary["edgeMax"]),holes=int(summary["missing"]),extra=int(summary["extra"]),sources=supply)

def summarize(rows,metric="good"):
    passed=failed=na=run=longest=0
    worst=None;hits=good=0;bad=Counter()
    for r in rows:
        h=r["hits"];g=r[metric]
        if not h:
            na+=1;run=0;continue
        hits+=h;good+=g
        if worst is None or g*worst[2]<worst[1]*h:worst=[r["k"],g,h]
        if 100*g>=95*h:passed+=1;run=0
        else:
            failed+=1;run+=1;longest=max(longest,run)
            bad.update(dict(zip(("source","lod","budget","phase","geometry"),r["causes"])))
    return dict(passed=passed,failed=failed,na=na,longest=longest,hits=hits,correct=good,worst=worst,badCauses=dict(bad))

def run(arm,name,force=False):
    folder=RESULTS/arm/name
    out=RESULTS/"rays"/arm/(name+".json.gz")
    report=RESULTS/"quality13"/arm/(name+".json")
    if report.exists() and out.exists() and not force and load(report).get("schema")==2:return
    m,_,rows=read(folder)
    sim=q.host(lab.SRC,lab.HOST)
    sim.obs.reference=lru_cache(maxsize=12)(sim.obs.reference)
    slots={};observations=[];prior=None;image=None;prevPhase=-1;maxY=maxContact=0.
    xyz=np.frombuffer(lab10.blob(folder,"xyz"),"<f4").reshape(-1,3,4) if m["detail"] else []
    v=0;deep=[];lastPanel=True;clock=0.;startMs=rows[0]["firstFlip"]/MS
    windows={};events=[]
    for r in rows:
        k=r["k"]
        if k:startMs+=r["interval"]/MS
        r["fromMainMs"]=startMs
        if r["done"]!=NONE:slots[r["slot"]]=q.triple(r["done"])
        panel=bool(r["screen"]&1)
        if r["screen"]&4:check_latch(r)
        if "active" not in r:continue
        if r["jump"] or (k==0 or r["legs"]!=prevPhase or panel!=lastPanel):
            events.append(k)
        if name.startswith("border") and k in (49,95,215,395,485,755,845,999): events.append(k)
        prevPhase=r["legs"];lastPanel=panel
        sim.media.cache=set(slots.values())
        signature=(tuple(r[j] for j in ("x","z","eye","h","yaw","pitch","nx","nz","pressure","tri")),
            r["plan"].tobytes(),r["active"].tobytes(),tuple(slots.items()))
        same=signature==prior
        actual=None
        if r["witness"]:actual=xyz[v:v+r["tri"]];v+=r["tri"]
        if not same or actual is not None:
            reb=q.rebuild(sim,r,actual)
            maxY=max(maxY,reb.get("maxY",0));maxContact=max(maxContact,reb["contactError"])
        if not same:image=score(sim,r,48,True)
        since=[e for e in events if 0<=k-e<=36]
        for event in since:
            if k==event:windows[event]=[0. if event==0 else startMs-r["whole"]/MS,None]
        due=[e for e in since if windows[e][1] is None and startMs-windows[e][0]>=500.5]
        for e in due:windows[e][1]=k
        if k in events or due or r["witness"]:
            hi=score(sim,r,144,False)
            if r["witness"]:
                length=sim.lib.proof(sim.unbounded.ctypes.data)
                hi["topology"]=q.incidence(sim.unbounded[:length])
            deep.append(dict(k=k,events=[e for e in since if e==k]+due,**hi))
        o=dict(k=k,panel=panel,phase=r["legs"],moving=bool(r["moved"]),elapsed=startMs,**image)
        observations.append(o);prior=signature
    assert v==len(xyz) and maxY<=.0001 and maxContact<=.0001
    assert max(x["seam"] for x in observations+deep)<=.001
    shown=[r for r in observations if not r["panel"] and r["k"]>=m["prepare"]]
    groups={"shown":shown,"panel":[r for r in observations if r["panel"]],"moving":[r for r in shown if r["moving"]],
        "still":[r for r in shown if not r["moving"]],"last256":shown[-256:]}
    groups["allShown"]=[r for r in observations if not r["panel"]]
    groups["preparation"]=[r for r in observations if r["k"]<m["prepare"]]
    if m["route"]>=30:
        for ph in range(8):groups["phase"+str(ph)]=[r for r in shown if r["phase"]==ph]
    report.parent.mkdir(parents=True,exist_ok=True);out.parent.mkdir(parents=True,exist_ok=True)
    byk={r["k"]:r for r in observations}
    stages=[]
    for lo,hi in zip(sorted({0,*[r["k"] for r in rows if r["jump"]]}),[r["k"] for r in rows if r["jump"] and r["k"]]+[len(rows)]):
        part=rows[lo:hi]
        origin=0. if not lo else part[0]["fromMainMs"]-part[0]["whole"]/MS
        def capture(row):
            if row is None:return None
            k=row["k"];im=byk.get(k,{})
            return dict(k=k,mainMs=row["fromMainMs"],sinceRequestMs=row["fromMainMs"]-origin,panel=bool(row["screen"]&1),
                good=im.get("good"),hits=im.get("hits"),full=im.get("full"),progress=row["screen"]>>8,
                active=row["n"],planned=row["count"],slots=row["resident"])
        before=[row for row in part if row["fromMainMs"]-origin<500.5]
        after=[row for row in part if row["fromMainMs"]-origin>=500.5]
        def first(fn):
            r=next((x for x in part if fn(x)),None)
            return None if r is None or r["k"] not in byk else [r["k"],byk[r["k"]]["elapsed"]]
        stages.append(dict(start=lo,ready=first(lambda r:bool(r["screen"]&2)),reveal=first(lambda r:not r["screen"]&1),
            firstG95=first(lambda r:r["k"] in byk and byk[r["k"]]["hits"] and byk[r["k"]]["good"]*100>=95*byk[r["k"]]["hits"]),
            accepted=first(lambda r:r["moved"]>0),requestMainMs=origin,
            external500ms=dict(prior=capture(before[-1] if before else None),atOrAfter=capture(after[0] if after else None),
                step30=capture(part[30] if len(part)>30 else None))))
    out.write_bytes(gzip.compress(json.dumps(observations,separators=(",",":")).encode(),compresslevel=5,mtime=0))
    doc=dict(schema=2,source=digest(folder/"H6.bin.gz"),recorded=len(rows),observed=len(observations),frames={g:summarize(a) for g,a in groups.items()},
        M1={g:summarize(a,"full") for g,a in groups.items()},deadlines=windows,deep=deep,entry=stages,
        maxSeam=max(x["seam"] for x in observations+deep),maxHeightWitness=maxY,maxContact=maxContact,witnessTriangles=v)
    save(report,doc)
    print(arm,name,"shown",doc["frames"]["shown"],"tail",doc["frames"]["last256"]["failed"],flush=True)

if __name__=="__main__":
    from concurrent.futures import ProcessPoolExecutor
    jobs=[(a,n) for label in sys.argv[1:] for a,*names in [label.split(":")] for n in names]
    with ProcessPoolExecutor(max(1,min(3,len(jobs)))) as pool:
        for result in [pool.submit(run,*job) for job in jobs]:result.result()
