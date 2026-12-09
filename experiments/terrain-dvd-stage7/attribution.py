"""Self time, eviction history, semantic stream identity and frozen inputs."""
import argparse
from pathlib import Path
import struct
from collections import Counter, defaultdict
from read7 import portable, unpack, surfaces, records, write_csv, MS, quant, CAM
from renderer import EXTRA, EXTRA_FIELDS
from endframe import FIELDS, KINDS, KEYS

NAMES=FIELDS+EXTRA_FIELDS+["attempts"]+["eval"+str(i) for i in range(8)]+"startEval resumeEval endEval abandonEval age observedPeak incoming protectedB freeBlock".split()
SCOPES=KINDS+EXTRA
KEY=KEYS+["cycles","bytes","blocks"]


def read(h,rows,raw):
    at=h["offset"]+h["pixels"]
    magic,size,stride,ls,count,lost,level,overflow=struct.unpack_from("<8I",raw,at)
    assert magic==0x36525042 and not(lost or level or overflow) and size==h["probe"],(count,lost,overflow)
    assert stride==len(NAMES)*4+12*len(SCOPES) and ls==4*len(KEY)
    at+=32
    ledger=records(raw,at+stride*len(rows),count,KEY)
    details=[];fmt=struct.Struct("<"+str(stride//4)+"I")
    for f,r in enumerate(rows):
        v=fmt.unpack_from(raw,at+f*stride)
        a=dict(zip(NAMES,v[:len(NAMES)],strict=True))
        assert a["iteration"]==f
        s=v[len(NAMES):]
        assert all(x<=y for x,y in zip(s[2::3],s[1::3]))
        a.update(zip(SCOPES,s[2::3],strict=True))
        a["residual"]=r["end"]-sum(s[2::3])
        assert a["residual"]>=0,(f,a["residual"])
        details.append(a)
    return details,ledger


def classify(h,rows,events,ledger):
    last={};exact={};leases={}
    by=defaultdict(list)
    for e in events:
        if e["kind"]==62:by[e["frame"]].append(e)
    frame=-1
    for e in ledger:
        while frame<e["frame"]:
            frame+=1
            for k in by[frame]:
                leases[h["posBase"]+(k["detail"]>>4)*16]=(k["id"],k["detail"]&15,k["gen"])
        slot=leases.get(e["pos"],(-1,-1,-1))
        e.update(node=slot[0],mask=slot[1],gen=slot[2])
        key=tuple(e[k] for k in ["cache"]+KEYS[4:])
        stream=e["cache"],e["pos"]
        old=last.get(stream);prior=exact.get(key)
        reason={3:"expired",4:"evicted",6:"refreshed"}.get(e["action"])
        if not reason:
            if prior and prior["action"] in (3,4):reason="TTL" if prior["action"]==3 else "eviction"
            elif not old:reason="first address"
            elif old["program"]!=e["program"] or old["variant"]!=e["variant"]:reason="program or variant"
            elif e["mask"]>=0 and old["mask"]!=e["mask"]:reason="new mask"
            elif any(e[k]!=old[k] for k in ("content","box","gen","count","node")):reason="content or generation"
            elif key not in exact:reason="other key at address"
            else:reason="unknown"
            last[stream]=e
        e.update(reason=reason,previous=prior["frame"] if prior else None)
        exact[key]=e


def summarize(ledger):
    groups=defaultdict(Counter)
    for e in ledger:
        category=["","BBox","Baked","retained"][e["cache"]]+"/"+e["reason"]
        groups[category].update(events=1,ms=e["cycles"]/MS,bytes=e["bytes"],blocks=e["blocks"])
    return dict(groups)


def analyze(case):
    h,rows,m,events,raw=unpack(case)
    detail,ledger=read(h,rows,raw)
    classify(h,rows,events,ledger)
    out=case/"decoded";out.mkdir(exist_ok=True)
    write_csv(out/"cache.csv.gz",ledger);write_csv(out/"scopes.csv.gz",detail)
    turn=h["turn"]
    def amounts(frames):
        frames=list(frames)
        return dict(selfMs={k:sum(detail[f][k] for f in frames)/MS for k in SCOPES+["residual"]},
                    rawMs=sum(rows[f]["end"] for f in frames)/MS,
                    counters={k:sum(detail[f][k] for f in frames) for k in EXTRA_FIELDS+FIELDS[4:6]+FIELDS[7:21]},
                    changes=summarize(e for e in ledger if e["frame"] in frameset) if (frameset:=set(frames)) else {})
    info=dict(all=amounts(range(1,len(rows))), auditTruncated=sum(max(0,d["attempts"]-8) for d in detail),
              maxTransition=max(d["observedPeak"] for d in detail), resumes=sum(bool(d["resumeEval"]) for d in detail))
    if turn<len(rows):
        info["turn"]=amounts([turn])
        info["repeats"]=[r["end"]/MS for r in rows[turn+1:turn+8]]
        if case.name=="freeze":
            cuts,draws,_=surfaces(h,rows,events)
            def sig(f):
                return ([rows[f][k] for k in CAM+["draw","cut","hash","generation","triangles","packages","records"]],
                        cuts[f],draws[f],[detail[f][k] for k in ("commands","bags","markers","commandHash")])
            assert all(sig(f)==sig(turn) for f in range(turn+1,len(rows)))
            info["frozen"]=True
    if case.name=="circuit":
        info["returns"]={f:amounts([f]) for f in [120,210,300,600,660,3660+210,3660+600]}
    if case.name=="dwell":
        info["returns"]={f:amounts([f]) for f in [360,480,720,1680,1860,2040]}
    portable.write(out/"attribution.json",info)
    print(case.parent.name,info.get("turn",{}).get("rawMs"),info["all"]["counters"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("work",type=Path);p.add_argument("labels",nargs="*")
    a=p.parse_args()
    for path in sorted((a.work/"runs").glob("*-probe-*/*/guest/payload.bin")):
        case=path.parents[1]
        if not a.labels or case.parent.name in a.labels:analyze(case)
