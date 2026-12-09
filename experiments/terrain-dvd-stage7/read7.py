"""Verify the single guest transfer, reconstruct published leases and time post-start frames."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import hashlib
import itertools
import re
import struct
import numpy as np
from PIL import Image
from compose7 import portable
from read6 import MS, FIELD, audit_stream, write_csv

HEAD = ("magic count turn fields mode video buffers " + " ".join(f"b{i}" for i in range(12)) +
        " size stride events lost mem memSize captures pixels probe boot origin wraps maxGap noTerrain initialized full maxHeap ioBytes"
        " ramStart topError frameCount offset shots eventCap memoryCap posBase colorBase store slots").split()
ROW = ("due set cut draw x y z atX atY atZ wait ended loop end stall select prepare service submit decode poll terrain "
       "operation flags triangles packages records hash transaction job funding page live retired "
       "generation sequence recording address present flips read0 read1 warm warmCount "
       "top journal reasons scan progress heapHigh tags io crc sent ready physical").split()
MEM = ("frame ticks heap free ram high top aux grave graveN entries table retained boxes stamps scratch terrainBaked "
       "terrainBounds crossSlots crossBounds active pinned pending cached retired largest freeArena gaps used peak held "
       "waiting evictions refusals waste records stack").split()
EVENT = "frame tick kind id gen birth detail".split()
COST = {int(m): tuple(map(int, (a,b,c))) for m,a,b,c in re.findall(
    r"\{strip16_(\d+), (\d+), (\d+), (\d+)\}", (portable.EXPERIMENT / "regular/regular_patterns.hpp").read_text())}
CAM = ROW[4:10]


def records(raw,offset,n,keys,wide=0,stride=0):
    fmt = struct.Struct("<"+"Q"*wide+"I"*(len(keys)-wide))
    assert not stride or fmt.size<=stride<fmt.size+8
    return [dict(zip(keys,fmt.unpack_from(raw, offset+i*(stride or fmt.size)),strict=True)) for i in range(n)]


def unpack(case):
    path = case / "guest/payload.bin"
    info = portable.read(path.with_name("run.json"))
    raw = path.read_bytes()
    assert info["passed"] and info["pine_entry"]["matches_elf"] and not info["hostfs"]
    assert hashlib.sha256(raw).hexdigest()==info["payload_sha256"] and not info["mailbox_words"][4]
    h, = records(raw,0,1,HEAD)
    n = h["count"]
    assert h["magic"]==0x37584451 and h["size"]==len(raw) and h["frameCount"]==n and not(h["topError"] or h["lost"]),h
    assert h["video"]==h["mode"]==1 and h["buffers"]==2
    assert all(abs(h[f"b{i}"]/FIELD-1)<.001 for i in range(12))
    assert h["shots"]==h["captures"] and h["pixels"]==448*448*4*h["shots"]
    assert h["maxGap"]<2**31 or (h["ioBytes"] and h["boot"]<=h["maxGap"]<3*2**30)
    assert h["noTerrain"] or info["mailbox_words"][18:20]==[3<<20,64]
    data = 4*len(HEAD)
    rows = records(raw,data,n,ROW,4,h["stride"])
    data += h["stride"]*n
    memory = records(raw,data,h["mem"],MEM,0,h["memSize"])
    for r in memory:
        if not h["noTerrain"]:
            assert sum(r[k] for k in ("active","pinned","pending","cached","retired","freeArena"))==3<<20
            assert r["used"]<=64 and r["largest"]<=r["freeArena"] and r["peak"]<=3<<20
    data += h["memSize"]*h["memoryCap"]
    events = records(raw,data,h["events"],EVENT)
    assert 0<=h["offset"]-data-28*h["eventCap"]<64
    for f,r in enumerate(rows):
        r.update(frame=f, work=r["loop"]-r["wait"], planner=r["select"]+r["prepare"]-r["service"],
                 period=r["set"]-rows[f-1]["set"] if f else 0, late=r["set"]-r["due"],
                 stream=r["service"]-r["decode"]+r["poll"], endTick=r["set"]+r["ended"])
        assert r["due"]==rows[0]["due"]+f*h["fields"]*FIELD and r["late"]>=0
        assert r["work"]>0 and r["planner"]>=0 and r["set"]<r["endTick"]
        if f:
            prev=rows[f-1]
            assert r["period"]>=h["fields"]*FIELD-.101*MS and r["set"]>prev["endTick"],(f,r["period"])
            assert r["recording"]==prev["recording"]+1 and r["sequence"]>prev["sequence"]
        assert r["flips"]==int(f>0 and not rows[f-1]["read0"])+int(bool(r["read0"]))
        if r["flips"]:
            assert r["present"]==(r["address"] if r["read0"] else rows[f-1]["address"])
    return h,rows,memory,events,raw


def surfaces(h,rows,events):
    by=defaultdict(list)
    for e in events:
        f=e["frame"]
        if e["kind"]==62 and e["gen"]<=5:
            e["time"]=0
        else:
            t=rows[f]["set"]
            e["time"]=t+((e["tick"]-t-h["origin"])&0xffffffff)
            assert t<=e["time"]<=rows[f]["endTick"],e
        by[f].append(e)
    slots={}; ready=set(range(1,6)); held=set(); previous=None
    changes=[]; cuts=[];draws=[];lastDraw={};active={};cancelled=set()
    for f,r in enumerate(rows):
        for e in by[f]:
            k,i,g,d=e["kind"],e["id"],e["gen"],e["detail"]
            if k==62:
                s=e["birth"]
                if s in slots:
                    assert f-lastDraw.get(s,-2)>=2
                    assert not (rows[f-1]["cut"]>>s)&1
                slots[s]=(i,d&15,g)
            elif k==1:
                held.add(g);cancelled.discard(g)
            elif k==3:
                assert g in held
                ready.add(g)
            elif k==4:
                assert g in held and g in ready and g not in cancelled,(f,e)
                held.remove(g)
            elif k==6:
                held.discard(g);cancelled.add(g)
            elif k==63:
                assert d>=2 and slots[e["birth"]][2]==g
            elif k==8:
                assert i not in active
                active[i]=f
            elif k==9:
                assert i in active
                active.pop(i)
        assert not r["draw"] & ~r["cut"]
        if not f or r["transaction"]:
            ids=[slots[s] for s in audit_stream.bits(r["cut"])]
            cut={i:m for i,m,g in ids}
            if not h["noTerrain"]:
                assert len(cut)==len(ids) and audit_stream.masks_for(cut)==cut,(f,cut)
                assert r["ready"]==len(previous if previous is not None else cut)
                if h["full"]:
                    assert all(g in ready for i,m,g in ids)
                if f:
                    ch=r["transaction"];p=(ch&0x7fffffff)-1
                    parent={p};children=set(range(4*p+1,4*p+5))
                    old,new=(children,parent) if ch>>31 else (parent,children)
                    assert set(previous)-set(cut)==old and set(cut)-set(previous)==new
            sig=" ".join(f"{i}:{m}" for i,m in sorted(cut.items()))
            changes.append(dict(frame=f,transaction=r["transaction"],leaves=len(cut),surface=sig))
            previous=cut
        elif not h["noTerrain"]:
            assert r["cut"]==rows[f-1]["cut"]
        for s in audit_stream.bits(r["draw"]):
            lastDraw[s]=f
        draw={slots[s][0]:slots[s][1] for s in audit_stream.bits(r["draw"])}
        assert draw.items()<=previous.items()
        cost=[COST[m] for m in draw.values()]
        assert [sum(x[j] for x in cost) for j in range(3)]==[r["records"],r["triangles"],r["packages"]],(f,draw,r)
        cuts.append(previous);draws.append(draw)
    return cuts,draws,changes


def quant(v):
    if not len(v):return {}
    return {**dict(zip(("p50","p95","p99","max"),map(float,np.percentile(v,[50,95,99,100])))), "sum":float(np.sum(v))}


def time_report(rows,step):
    data=rows[1:]
    times={k:quant([r[k]/MS for r in data]) for k in
           "work planner period terrain prepare select service submit stream poll decode operation end stall wait late warm".split()}
    times["terrainUpdate"]=quant([(r["terrain"]+r["warm"])/MS for r in data])
    times["allWithEnd"]=quant([(r["terrain"]+r["warm"]+r["end"])/MS for r in data])
    flags={name:sum(bool(r["flags"]&1<<i) for r in data) for i,name in enumerate(
        "deferred abandoned continued invalidated reused overGeom cancels cacheHit read hits misses".split())}
    groups={name:quant([r["planner"]/MS for r in data if r["flags"]&1<<i]) for i,name in enumerate(flags)}
    counts={}
    for name,key,limit in (("over10","work",10*MS),("overField","work",FIELD),("missed","period",step+MS*.1),("over15k","triangles",15000)):
        spans=[len(list(group)) for hit,group in itertools.groupby(r[key]>limit for r in data) if hit]
        counts[name]=dict(n=sum(spans),share=sum(spans)/len(data),longest=max(spans,default=0),runs=len(spans))
    top=sorted(data,key=lambda r:-r["work"])[:12]
    return dict(times=times,counts=counts,flags=flags,groups=groups,
                peaks=[(r["frame"],r["work"]/MS,r["end"]/MS,r["triangles"]) for r in top],
                over10bySecond=Counter(int((r["set"]-rows[0]["set"])/MS/1000) for r in data if r["work"]>10*MS),
                maxTriangles=max(r["triangles"] for r in data),finalSlip=rows[-1]["late"]/MS)


def analyze(case):
    h,rows,mem,events,raw=unpack(case)
    cuts,draws,changes=surfaces(h,rows,events)
    out=case/"decoded";out.mkdir(exist_ok=True)
    write_csv(out/"series.csv.gz",rows)
    write_csv(out/"memory.csv.gz",mem)
    write_csv(out/"surfaces.csv.gz",changes)
    if events:write_csv(out/"events.csv.gz",events)
    shots=[];offset=h["offset"]
    cams=b"".join(struct.pack("<6I",*(r[k] for k in CAM)) for r in rows)
    positions=np.frombuffer(cams,"<f4").reshape(-1,6)
    for f,r in enumerate(rows):
        if not r["read0"]:continue
        assert r["ended"]<r["read0"]<r["read1"]
        rgb=np.frombuffer(raw,"u1",count=448*448*4,offset=offset).reshape(448,448,4)[:,:,:3]
        offset+=448*448*4
        Image.fromarray(rgb).save(out/f"gs-{f}.png")
        shots.append(dict(frame=f,pose=positions[f].tolist(),cut=cuts[f],draw=draws[f],recording=r["recording"],
                          set=r["set"],address=r["address"],read0=r["read0"],read1=r["read1"],
                          rgbSHA256=hashlib.sha256(rgb.tobytes()).hexdigest()))
    if shots:portable.write(out/"shots.json",shots)
    summary=time_report(rows,h["fields"]*FIELD)
    summary.update(header=h,camera=hashlib.sha256(cams).hexdigest(),events=Counter(e["kind"] for e in events),
                   publications=len(changes)-1,memory={k:max(r[k] for r in mem) for k in MEM},minRAM=min(r["ram"] for r in mem))
    if case.name in ("T2","T340","T320","T9"):
        xz=positions[120:1321,::2][:,:2]
        summary["speed"]=float(np.linalg.norm(np.diff(xz,axis=0),axis=1).sum()*MS*1000/(rows[1320]["set"]-rows[120]["set"]))
    if h["turn"]<len(rows):
        r=rows[h["turn"]]
        summary["turn"]={k:r[k]/MS for k in ("work","end","planner","terrain","late","warm")}
        summary["turn"].update(triangles=r["triangles"],packages=r["packages"],leaves=len(cuts[h["turn"]]))
    portable.write(out/"summary.json",summary)
    print(case.parent.name,summary.get("turn"),summary["counts"]["over10"],summary["flags"],flush=True)
    return summary


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path);p.add_argument("labels",nargs="*")
    a=p.parse_args()
    for path in sorted((a.work/"runs").glob("*/*/guest/payload.bin")):
        case=path.parents[1]
        if not a.labels or case.parent.name in a.labels:analyze(case)
