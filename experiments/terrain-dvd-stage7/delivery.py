"""Independent compatible coverage and mutually exclusive observed wait states."""
import argparse
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
from read7 import portable, unpack, surfaces, write_csv, MS, FIELD, quant
from targets7 import solve, load_targets
from restart import coverage, deadlines3

WAIT=("other transaction","donor","disc outstanding","preparing grid","ready or validating","assessing","slot limit",
      "arena limit","protected or recovery","visible budget","shape or data","rank or not selected","over budget",
      "drawing or culling","stitch or neighbor","unresolved")


def evidence(case,h,rows,events):
    transfers={}; jobs=[]; job=None; variants=defaultdict(list); by=defaultdict(list)
    published={}; group=None
    for e in events:by[e["frame"]].append(e)
    for f,r in enumerate(rows):
        for e in by[f]:
            k,n,g,b,d=[e[x] for x in ("kind","id","gen","birth","detail")]
            t=e["time"]
            if k==52:group=(n,g)
            if k==53 and group and group[0]==n:group=None
            if k==60:
                job=dict(tx=len(jobs)+1,parent=n,kind=g,revision=b,accepted=f,tick=t,variants=d,
                         end=None,exit="pending",beneficiary=(r["funding"]&65535)-1,donor=(r["funding"]>>16)-1,
                         retainedGridBytes=0,firstRequest=None,lastReady=None,io=[],ids=[],gain=[],firstDraw=None)
                if group:job.update(beneficiary=group[0],donor=group[1])
                jobs.append(job)
            if k==8:
                transfers[n]=dict(sequence=n,lba=b,bytes=d*2048,issue=f,start=t,done=None,finish=None,ok=None)
            if k==11:
                assert job and d in transfers
                transfers[d].update(node=n,gen=g,tx=job["tx"])
                job["io"].append(d)
                if job["firstRequest"] is None:job["firstRequest"]=f
            if k==9:
                transfers[n].update(done=f,finish=t,ok=bool(d))
            if k==61:
                assert job
                job["ids"].append([n,g,b,d]);job["retainedGridBytes"]+=b
            if k==4:published[g]=job
            if k==5 and g in published and published[g]["firstDraw"] is None:published[g]["firstDraw"]=f
            if k in (1,2,3,4,5,6,64):
                origin=published.get(g) if k==5 else job
                variants[n].append((f,k,g,t,origin["tx"] if origin else 0))
            if k==3:job["lastReady"]=f
            if k in (4,6):job.update(end=f,exit="published" if k==4 else "cancelled",endTick=t)
        if job and job["end"]==f and job["exit"]=="published":
            r["publishedTx"]=job["tx"]
        else:r["publishedTx"]=0
    return jobs,transfers,variants


def classify(r,node,mask,cut,visible,per):
    if node in visible:return "drawing or culling"
    if node in cut:return "stitch or neighbor"
    coarse=next((x for x in deadlines3.ancestors(node) if x in cut),None)
    if coarse is None:return "unresolved"
    parent=(r["job"]&65535)-1
    beneficiary=(r["funding"]&65535)-1
    if parent>=0:
        if parent!=coarse:return "donor" if beneficiary==coarse else "other transaction"
        if r["page"]>>31 and not r["decode"]:return "disc outstanding"
        if r["decode"] or r["sent"]:return "preparing grid"
        return "ready or validating"
    if r["flags"]&32:return "over budget"
    if (r["journal"]&2047)-1==coarse:return "assessing"
    reason=per.get(coarse)
    if reason is None and r["top"]==coarse+1:
        reason=r["reasons"]&255
        if reason and reason&(reason-1):reason=None
    if reason:
        if reason==128:return "assessing"
        if reason&4:return "slot limit"
        if reason&8:return "arena limit"
        if reason&32:return "protected or recovery"
        if reason&2:return "visible budget"
        return "shape or data"
    return "rank or not selected"


def counts(done,n):
    served=[e for e in done if e["first"] is not None]
    ontime=sum(e["inTime"] for e in done)
    return dict(total=len(done),served=len(served),onTime=ontime,late=len(served)-ontime,
                within30indices=sum(e["frames"] is not None and e["frames"]<=30 for e in done),
                expired=sum(e["first"] is None and e["end"]<n for e in done),
                open=sum(e["first"] is None and e["end"]==n for e in done),delayMs=quant([e["ms"] for e in served]))


def analyze(work,case):
    h,rows,mem,events,raw=unpack(case)
    if h["noTerrain"]:return
    cuts,draws,changes=surfaces(h,rows,events)
    jobs,transfers,stages=evidence(case,h,rows,events)
    query=[{} for _ in rows]
    if h["probe"]:
        from attribution import read
        details=read(h,rows,raw)[0]
        for f,d in enumerate(details):
            for ix in range(min(8,d["attempts"])):
                key=d["eval"+str(ix)]
                if key and (key>>22)&3==0:query[f][(key&2047)-1]=key>>24
    target=solve(work,rows)
    wanted=load_targets(target)
    assert len(rows)==len(wanted)
    done=[];active={};n=len(rows);out=case/"decoded";out.mkdir(exist_ok=True)
    total=Counter()
    for f,(r,cut,draw,want) in enumerate(zip(rows,cuts,draws,wanted)):
        available=coverage(cut,cut,want); actual=coverage(draw,draw,want)
        if r["publishedTx"]:
            jobs[r["publishedTx"]-1]["gain"]=sorted(actual-coverage(cuts[f-1],cuts[f-1],want))
        for key in list(active):
            if want.get(key[0])!=key[1]:
                a=active.pop(key);a.update(end=f,exit="changed" if key[0] in want else "expired")
                done.append(a)
        span=rows[f+1]["set"]-r["set"] if f+1<n else r["ended"]
        for node,mask in want.items():
            key=(node,mask)
            if key not in active:
                active[key]=dict(node=node,mask=mask,birth=f,first=None,exact=None,firstSelection=None,
                                 firstEvaluation=None,firstPublished=None,firstTx=None,firstContributor=None,
                                 firstGen=None,accepted=None,request=None,completion=None,wait=Counter())
            a=active[key]
            if a["exact"] is None and draw.get(node)==mask:a["exact"]=f
            if a["first"] is not None:continue
            if node in available and a["firstPublished"] is None:a["firstPublished"]=f
            if node in actual:
                a["first"]=f
                # Trace a concrete submitted node and generation, including a finer descendant.
                hit=next(i for i in draw if i==node or node in deadlines3.ancestors(i))
                a["firstContributor"]=hit
                record=next((x for x in reversed(stages[hit]) if x[0]<=f and x[1]==4),None)
                if record:
                    _,_,gen,_,tx=record
                    j=jobs[tx-1]
                    io=[transfers[s] for s in j["io"] if transfers[s]["gen"]==gen]
                    a.update(firstTx=tx,firstGen=gen,accepted=j["accepted"],
                             request=io[0]["issue"] if io else None,completion=io[-1]["done"] if io else None)
                continue
            parent=next((x for x in deadlines3.ancestors(node) if x in cut),None)
            if parent is not None:
                if a["firstSelection"] is None and r["top"]==parent+1:a["firstSelection"]=f
                if a["firstEvaluation"] is None and (parent in query[f] or (r["journal"]&2047)==parent+1):a["firstEvaluation"]=f
            category=classify(r,node,mask,cut,available,query[f])
            a["wait"][category]+=span
    for a in active.values():
        a.update(end=n,exit="capture end");done.append(a)
    for a in done:
        w=a.pop("wait")
        b,e,f=a["birth"],a["end"],a["first"]
        a.update(held30=e-b>=30,frames=None if f is None else f-b,ms=None if f is None else (rows[f]["endTick"]-rows[b]["set"])/MS)
        a["inTime"]=f is not None and a["ms"]<=30*FIELD/MS
        a.update(birthTick=rows[b]["set"],firstEndTick=None if f is None else rows[f]["endTick"],
                 slipMs=None if f is None else rows[f]["late"]/MS)
        a["dominant"]=w.most_common(1)[0][0] if w else "already drawn"
        if a["held30"]:total.update(w)
        a.update({k:w[k]/MS for k in WAIT})
        for kind,name in [(1,"lease"),(2,"read"),(3,"ready"),(4,"published"),(5,"newDraw"),(6,"cancel")]:
            a[name]=next((j for j,k,g,t,tx in stages[a["node"]] if b<=j<e and k==kind),None)
    persistent=[a for a in done if a["held30"]]
    result=dict(target=target.name,sha=portable.sha(target),held=counts(persistent,n),all=counts(done,n),
                shortCensored=sum(a["end"]==n and not a["held30"] for a in done),
                waitMs={k:total[k]/MS for k in WAIT},
                dominant=Counter(a["dominant"] for a in persistent if not a["inTime"]),
                outcomes=Counter(j["exit"] for j in jobs),requests=len(transfers),
                discMs=quant([(t["finish"]-t["start"])/MS for t in transfers.values() if t["finish"]]),
                examples=sorted((a for a in persistent if not a["inTime"]),key=lambda a:-sum(a[k] for k in WAIT))[:6])
    if jobs:
        for i,j in enumerate(jobs):
            j["linked"]=None
            if j["kind"]==2 and j["beneficiary"]>=0:
                for q in jobs[i+1:]:
                    if q["parent"]==j["beneficiary"] and q["kind"]==1 and q["exit"]=="published":
                        j["linked"]=q["tx"];break
                    if q["beneficiary"]!=j["beneficiary"]:break
        result.update(usefulLinks=sum(bool(j["linked"] and jobs[j["linked"]-1]["gain"]) for j in jobs),
                      donors=sum(j["kind"]==2 and j["beneficiary"]>=0 for j in jobs),
                      linked=sum(bool(j["linked"]) for j in jobs),gains=sum(bool(j["gain"]) for j in jobs))
        portable.write(out/"transactions.json",dict(jobs=jobs,reads=list(transfers.values())))
    if done:write_csv(out/"episodes.csv.gz",done)
    portable.write(out/"delivery.json",result)
    print(case.parent.name,result["held"],Counter(result["waitMs"]).most_common(3),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("work",type=Path);p.add_argument("labels",nargs="*")
    a=p.parse_args()
    for path in sorted((a.work/"runs").glob("*/*/guest/payload.bin")):
        case=path.parents[1]
        if not a.labels or case.parent.name in a.labels:analyze(a.work,case)
