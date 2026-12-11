"""Verify the guest response to addressed keyboard edges and a real optical return of the minimal ELF."""
from lab12 import *
import gzip, re, math
from collections import Counter

def session(arm,label):
    folder=RESULTS/arm/label
    data=json.loads(gzip.decompress((folder/"threads.json.gz").read_bytes()))
    _,tail,rows=read(folder)
    counters=summary(folder)
    ticks=[]
    for _,line in data["markers"]:
        m=re.search(r"H12 input k=(\d+) panel=(\d+) pad=(\d+) fast=(\d+) fly=(\d+) h=([\d.-]+) x=([\d.-]+) z=([\d.-]+) yaw=([\d.-]+)",line)
        if m:
            names="frame panel pad fast fly h x z yaw".split()
            ticks.append({k:(int(v) if i<5 else float(v)) for i,(k,v) in enumerate(zip(names,m.groups()))})
    assert ticks and all(a["frame"]<b["frame"] for a,b in zip(ticks,ticks[1:]))
    start=ticks[0];far=max(ticks,key=lambda v:math.hypot(v["x"]-start["x"],v["z"]-start["z"]))
    gap=lambda q:math.hypot(q["x"]-start["x"],q["z"]-start["z"])
    out=dict(elf=load(folder/"run.json")["elf"],targets=data["windows"],edges=len(data["keyboard"]),
        delivered=sum(e[-1] for e in data["keyboard"]),markers=len(ticks),first=start,furthest=far,last=ticks[-1],
        furthestMetres=gap(far),endMetres=gap(ticks[-1]),readRequests=counters["reads"],installed=counters["installs"],
        evictions=counters["evicts"],travel=counters["moved"],pending=tail["pending"]!=NONE,
        visibleModes=sorted({(v["fly"],v["fast"]) for v in ticks if not v["panel"]}),
        visibleHeight=[min(v["h"] for v in ticks if not v["panel"]),max(v["h"] for v in ticks if not v["panel"])])
    if rows:
        firstWorld=next(r for r in rows if not r["screen"]&1);g=rows[firstWorld["k"]:]
        reveal=rows[firstWorld["k"]-1:firstWorld["k"]+2]
        out.update(firstWorld=firstWorld["k"],firstMoved=next((r["k"] for r in g if r["moved"]),None),
            hiddenMove=sum(r["moved"] for r in rows if r["screen"]&4),stopped=sum(not r["asked"] for r in g),
            denied=sum(bool(r["asked"] and r["reason"]) for r in g),clipFrames=dict(Counter(r["clip"] for r in g)),
            fastest= max(math.hypot(r["vx"],r["vz"]) for r in g),reveal=[{key:r[key] for key in
                "k screen px pz eye h yaw pitch asked moved".split()} for r in reveal])
    return out

if __name__=="__main__":
    result={}
    for arm,label in [("B","keyboard_10_1_3"),("B","keyboard-mapped_10_1_3"),
                      ("play","shortreturn_10_1_3"),("terrain12","shortreturn_10_1_0")]:
        result[arm+"/"+label]=d=session(arm,label)
        if label=="keyboard_10_1_3":assert d["edges"]==d["travel"]==0
        elif label.startswith("shortreturn"):
            assert d["delivered"]==d["edges"]>0 and d["evictions"]>0 and d["furthestMetres"]>=1450
            assert d["endMetres"]<32 and d["travel"]>=2900 and not d["pending"],d
        else:
            assert d["delivered"]==d["edges"]>0 and d["travel"]>0 and d["hiddenMove"]==0
    save(RESULTS/"controls.json",result)
