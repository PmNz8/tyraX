"""Reconcile replays, slot lifetimes, restart progress, holds, and one failed request."""
from collections import Counter, defaultdict
import hashlib
import itertools
from pathlib import Path
import sys
import numpy as np
from read7 import CAM, MS, portable, quant, surfaces, unpack
from attribution import read, classify

def digest(data):
    return hashlib.sha256(repr(data).encode("ascii")).hexdigest()


def freeze(work):
    results={}
    for arm in ("B","R1","R2","R12"):
        case=work/"runs"/f"{arm}-freeze-probe-1-1"/"freeze"
        h,rs,memory,events,raw=unpack(case)
        cuts,draws,_=surfaces(h,rs,events)
        detail,log=read(h,rs,raw)
        classify(h,rs,events,log)
        f=h["turn"]
        data=portable.read(case/"decoded/attribution.json")
        assert data["frozen"]
        history=lambda values:[k for k,g in itertools.groupby(tuple(sorted(i.items())) for i in values)]
        semantic=lambda i:([rs[i][k] for k in CAM+["hash","records","triangles","packages"]],
                            sorted(cuts[i].items()),sorted(draws[i].items()),
                            [detail[i][k] for k in ["commands","markers","bags","launches"]])
        frame=semantic(f)
        assert all(frame==semantic(i) for i in range(f+1,len(rs)))
        if arm=="B":
            baseline=frame;control=cuts;ordered=history(draws),history(cuts)
        out=dict(turn=digest(frame),history=digest((history(draws),history(cuts))),
                 sameTurn=frame==baseline,sameOrderedStates=(history(draws),history(cuts))==ordered,
                 differentIndices=sum(a!=b for a,b in zip(control,cuts)),cold=rs[f]["end"]/MS,
                 warm=quant([r["end"]/MS for r in rs[f+1:]]),turnStats=data["turn"],
                 before=Counter(f'{i["cache"]}-{i["action"]}' for i in log if i["frame"]<f))
        results[arm]=out
    assert all(v["sameTurn"] for v in results.values())
    portable.write(work/"freeze.json",results)


def faults(events):
    def one(k,seq=None):
        e,=[e for e in events if e["kind"]==k and (seq is None or e["id"]==seq)]
        return e
    cancel=one(66);bad=one(65);seq=cancel["gen"]
    issue=one(8,seq);done=one(9,seq)
    assert issue["time"]<cancel["time"]<bad["time"]<=done["time"] and bad["id"]==seq and not done["detail"]
    assert done["frame"]-issue["frame"]>=5
    req,=[e for e in events if e["kind"]==11 and e["detail"]==seq]
    gen=req["gen"]
    initial=next(e for e in events if e["kind"]==62 and e["gen"]==gen)
    slot=initial["birth"]
    reuse=next(e for e in events if e["kind"]==62 and e["birth"]==slot and e["gen"]>gen)
    retried=next(e for e in events if e["kind"]==8 and e["birth"]==issue["birth"] and e["time"]>done["time"])
    success=one(9,retried["id"]);assert success["detail"] and success["frame"]-retried["frame"]>=5
    mine=[e for e in events if e["gen"]==gen and e["kind"] in (1,2,3,4,5,6,63)]
    assert any(e["kind"]==6 and e["frame"]==cancel["frame"] for e in mine)
    assert all(success["time"]<=e["time"]<reuse["time"] for e in mine if e["kind"] in (3,4,5))
    assert any(e["kind"]==4 and e["time"]>reuse["time"] for e in events)
    return dict(issue=issue,cancel=cancel,error=bad,done=done,retry=retried,recovered=success,slot=slot,
                generation=gen,life=mine,reused=reuse,publicationsAfterReuse=sum(e["kind"]==4 and e["time"]>reuse["time"] for e in events))


def window(rs,cuts,draws,events,a,b):
    seg=rs[a:b]
    grouped=[(k,len(list(g))) for k,g in itertools.groupby(tuple(sorted(c.items())) for c in cuts[a:b])]
    diff=Counter(k for k,n in grouped)
    return dict(start=a,stop=b,elapsedMs=(seg[-1]["endTick"]-seg[0]["set"])/MS,
                work=quant([r["work"]/MS for r in seg]),planner=quant([r["planner"]/MS for r in seg]),
                states=len(diff),returns=sum(v-1 for v in diff.values()),stableTail=grouped[-1][1],
                leaves=[(len(k),n,digest(k)[:12]) for k,n in grouped],uniqueDraws=len({tuple(sorted(c.items())) for c in draws[a:b]}),
                maxQ=max((r["progress"]>>16)&255 for r in seg),maxSlots=max(r["cut"].bit_count() for r in seg),
                reads=sum(bool(r["flags"]&256) for r in seg),cacheFrames=sum(bool(r["flags"]&128) for r in seg),
                maxTriangles=max(r["triangles"] for r in seg),changes=sum(bool(r["transaction"]) for r in seg),
                deferred=sum(r["flags"]&1 for r in seg),maxRetired=max(r["retired"] for r in seg))


def analyze(case):
    h,rs,mem,events,raw=unpack(case)
    if h["noTerrain"]:return
    cuts,draws,_=surfaces(h,rs,events)
    out=case/"decoded"
    route=case.name
    d=dict(ms=(rs[-1]["endTick"]-rs[0]["set"])/MS,windows={},leaseReplacements=0,addressChanges=0,
           maxQueue=max((r["progress"]>>16)&255 for r in rs),maxRetired=max(r["retired"] for r in rs),
           maxAtomCount=max((r["scan"]>>8)&255 for r in rs),maxQueries=max(r["scan"]>>16 for r in rs),
           deferredFrames=sum(bool(r["flags"]&1) for r in rs),continuedFrames=sum(bool(r["flags"]&4) for r in rs),
           actualPeriodOverField=sum(r["period"]>4920115 for r in rs[1:]),
           skippedCoverage=0,workMaxFrame=max(range(1,len(rs)),key=lambda i:rs[i]["work"]),
           plannerMaxFrame=max(range(1,len(rs)),key=lambda i:rs[i]["planner"]))
    starts=[i for i in range(1,len(rs)) if rs[i]["triangles"]>15000>=rs[i-1]["triangles"]]
    d["excursions"]=[]
    for f in starts:
        end=next((k for k in range(f,len(rs)) if rs[k]["triangles"]<=15000),len(rs))
        d["excursions"].append(dict(start=f,length=end-f,camera=any(rs[f][k]!=rs[f-1][k] for k in CAM),
            publication=bool(rs[f]["transaction"]),sameCut=cuts[f]==cuts[f-1],peak=max(r["triangles"] for r in rs[f:end]),
            previous=rs[f-1]["triangles"],newBags=len(draws[f].keys()-draws[f-1].keys())))
    def seg(name,a,b):d["windows"][name]=window(rs,cuts,draws,events,a,b)
    if route=="T1":
        seg("approach",0,1188);seg("turn",1188,1308);seg("second",1980,2100)
    if route in ("T2","T9"):
        seg("stop",1320,1920);seg("restart",1920,2400)
        assert all(all(r[k]==rs[1320][k] for k in CAM) for r in rs[1320:1920])
    if route=="dwell":
        seg("brief",360,480);seg("long",720,1680);seg("turn",1860,2040)
        assert all(all(r[k]==rs[720][k] for k in CAM) for r in rs[720:1680])
    if route=="circuit":
        assert d["ms"]>180000
        for lap in range(3):
            start=lap*3660
            for name,a,b in [("turn",0,840),("border",840,930),("corner",930,1020),("within",1020,1110),
                             ("direction",1110,1200),("edges",1200,2940),("high",1680,2440),("hold",2940,3480),("restart",3480,3660)]:
                seg(f"{lap+1}-{name}",start+a,start+b)
            assert all(all(r[k]==rs[start+2940][k] for k in CAM) for r in rs[start+2940:start+3480])
        assert all(all(r[k]==rs[f%3660][k] for k in CAM) for f,r in enumerate(rs))
    if route=="T9":d["fault"]=faults(events)
    if h["full"]:
        tx=portable.read(out/"transactions.json")
        jobs=tx["jobs"];reads=tx["reads"]
        durations=[j["end"]-j["accepted"]+1 for j in jobs if j["exit"]=="published"]
        d["jobs"]=dict(publicationFrames=quant(durations),publishedWithNoRead=sum(not j["io"] and j["exit"]=="published" for j in jobs),
            allReady=sum(all(v[-1]==3 for v in j["ids"]) and j["exit"]=="published" for j in jobs),
            neverDrew=sum(j["firstDraw"] is None and j["exit"]=="published" for j in jobs),
            cancelled=sum(j["exit"]=="cancelled" for j in jobs),
            gridBytes=sum(r["sent"] for r in rs),readBytes=sum(t["bytes"] for t in reads),
            bytesOnCancelledJobs=sum(t["bytes"] for t in reads if jobs[t["tx"]-1]["exit"]=="cancelled"),
            residentHits=sum(e["kind"]==64 for e in events),failures=sum(t["ok"] is False for t in reads))
        if h["ioBytes"]:assert not reads and d["jobs"]["residentHits"]>0
        if route=="T2":
            later=[j for j in jobs if j["accepted"]>=1920]
            d["restart"]=dict(firstAdmission=later[0] if later else None,
                firstGain=next((j for j in later if j["gain"]),None),
                firstRead=next((t for t in reads if t["issue"]>=1920),None),
                firstPublication=next((j for j in jobs if j["exit"]=="published" and j["end"]>=1920),None))
    if h["probe"]:
        details,log=read(h,rs,raw)
        attempts=Counter()
        for row in details:
            for i in range(min(row["attempts"],8)):
                v=row["eval"+str(i)];attempts[((v>>22)&3,v>>24)]+=1
        d["proof"]=dict(sampled={f"{kind}-{reason}":n for (kind,reason),n in attempts.items()},
                  total=sum(a["attempts"] for a in details),atLeastOneStart=sum(bool(a["startEval"]) for a in details),
                  atLeastOneResume=sum(bool(a["resumeEval"]) for a in details),atLeastOneEnd=sum(bool(a["endEval"]) for a in details),
                  abandoned=sum(bool(a["abandonEval"]) for a in details),over64=sum(a["observedPeak"]>64 for a in details),
                  maxPeak=max(a["observedPeak"] for a in details),maxAge=max(a["age"] for a in details),
                  maxProtectedPlusIncoming=max(a["incoming"]+a["protectedB"] for a in details),
                  minLargestWhereObserved=min((a["freeBlock"] for a in details if a["freeBlock"]),default=None))
    slots={};addresses={};by=defaultdict(list);used=defaultdict(list);warm=[]
    for e in events:by[e["frame"]].append(e)
    for f,r in enumerate(rs):
        for e in by[f]:
            if e["kind"]==62:
                s=e["birth"];addr=e["detail"]>>4
                d["leaseReplacements"]+=s in slots;d["addressChanges"]+=addr in addresses
                slots[s]=addresses[addr]=e["gen"]
            if e["kind"]==67:warm.append(e)
        mask=r["draw"]
        while mask:
            s=(mask&-mask).bit_length()-1;used[slots[s]].append(f);mask&=mask-1
    if any(r["warm"] for r in rs):
        d["warm"]=dict(tried=sum(r["warmCount"]>0 for r in rs),baked=sum(r["warmCount"]==2 for r in rs),
                       overBudget=sum(r["warm"]>.6*MS for r in rs),sumMs=sum(r["warm"] for r in rs)/MS,
                       maxMs=max(r["warm"] for r in rs)/MS)
        if h["full"]:
            delays=[next((i-e["frame"] for i in used[e["gen"]] if i>=e["frame"]),None) for e in warm]
            d["warm"].update(traced=len(warm),reachedWithin180=sum(i is not None and i<180 for i in delays),
                             neverDrawnAgain=delays.count(None),later=quant([i for i in delays if i is not None]))
    portable.write(out/"checks.json",d)


if __name__=="__main__":
    w=Path(sys.argv[1]).resolve()
    for path in sorted((w/"runs").glob("*/*/decoded/delivery.json")):
        case=path.parents[1]
        if not sys.argv[2:] or case.parent.name in sys.argv[2:]:analyze(case)
    if not sys.argv[2:]:freeze(w)
