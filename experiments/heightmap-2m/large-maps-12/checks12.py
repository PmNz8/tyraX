"""Join independent acceptance measurements and preserve scenario-specific exceptions."""
from lab12 import *
import math,re,gzip
from collections import Counter
import numpy as np

def tests():
    from offline12 import jobs
    for group in ("geometry","surfaces","actors","entries"):
        for action,arm,*parts in jobs(group):
            name=parts[-1]
            if action=="observe":
                needed=["common"] if parts[0].startswith("vs-") else ["observer","quality"]
            else:
                needed={"camera":["camera","placement"],"motion":["motion"],"entry":["entry"]}[action]
            for kind in needed:
                ext=".json.gz" if kind in ("common","quality") else ".json"
                assert (RESULTS/kind/arm/(name+ext)).is_file(),(group,kind,arm,name)
    stock=load(RESULTS/"pin.json");assert stock["backup"]==REPORT_REV and stock["base"]==BASE_REV
    schedule=load(RESULTS/"schedule.json");measured={(r["arm"],r["label"]) for r in schedule}
    assert [r["start"] for r in schedule]==sorted(r["start"] for r in schedule)
    pairs=load(RESULTS/"pairs.json");assert len(pairs)==12
    limits=[];hist={}
    for arm in ["A","B"]:
        for name,n in [("flight_10_0_0",800),("diagonal_10_0_0",800),("reserve_10_0_0",800),
                ("pivot_10_0_0",180),("pivot_10_1_3",180),("mix_10_1_3",540),("pad_10_1_3",820),
                ("speed20-1_10_1_3",2372),("speed40-1_10_1_3",1187)]:
            rec=load(RESULTS/"observer"/arm/(name+".json"))
            assert rec["kind"]=="dense" and rec["observed"]==n
            hist[arm+"/"+name]={"n":n,"geometry":rec["geometric"],"phase":rec["credit"]}
            if rec["geometric"]["passed"]!=n:limits.append([arm,name,"geometric threshold"])
    entrances={}
    for p in (RESULTS/"entry").glob("*/*.json"):
        arm=p.parent.name
        key=arm+"/"+p.stem;windows=load(p)["windows"];entrances[key]=[]
        for w in windows:
            if not w["firstWorld"]:
                assert not w["accepted"]
            else:
                assert w["firstContact"]["k"]<=w["firstWorld"]["k"]
                assert w["enabled"] is None or w["enabled"]["k"]>w["firstWorld"]["k"]
            missing=w["shown"]["n"]-w["shown"]["geometric"]
            if missing:limits.append([key,w["first"]["i"],"visible geometric misses",missing])
            entrances[key].append(dict(hidden=w["hidden"],shown=w["shown"]["n"],missing=missing,
                firstWorld=w["firstWorld"]["atMs"] if w["firstWorld"] else None))
        if p.stem.startswith("relocate"):
            assert len(windows)==4 and windows[2]["firstWorld"] is None and windows[2]["accepted"] is None
            assert windows[-1]["lateCompletions"]>=1
    terrain={}
    for p in (RESULTS/"observer").glob("*/*.json"):
        o=load(p)
        assert not o["unmatched"] and not o["survivors"] and o["maxY"]<=.0001 and o["maxSeam"]<=.001
        if o["kind"]=="route":
            media=load(RESULTS/"audit"/p.parent.name/(p.name))["media"]
            assert o["visitsAtInstallation"]==media["installs"]
            assert media["differentReread"]>0 and not media["pending"]
        terrain[p.parent.name+"/"+p.stem]=[o["kind"],o["observed"],o["controlled"],o["maxY"],o["maxSeam"],o["witnessFrames"]]
    placement={}
    for p in (RESULTS/"placement").glob("*/*.json"):
        a=load(p);v=a["visible"]
        assert not a["selectionErrors"] and not a.get("driftMismatch",[])
        if v["n"]:assert v["span"]==v["travel"]==0
        if a["exposedPoints"]:limits.append([p.parent.name,p.stem,"exposed building samples",a["exposedPoints"]])
        placement[p.parent.name+"/"+p.stem]=dict(frames=a["frames"],samples=a["footprintSamples"],exposed=a["exposedPoints"],
            sites=v.get("sites",0),reentries=a["reentries"],span=v.get("span",0),worst=v.get("maxError"))
    camera={}
    for p in (RESULTS/"camera").glob("*/*.json"):
        a=load(p);camera[p.parent.name+"/"+p.stem]=a["withinPad"]
        if a["withinPad"]:limits.append([p.parent.name,p.stem,"actor crop inside pad range",a["withinPad"]])
    mem=load(RESULTS/"memory.json")
    assert mem["play"]["maxProcess"]<=6340608 and mem["terrain12"]["maxTerrain"]<=4499327
    gs=max(pair["work"]["bytesGS"]["max"] for pair in pairs.values())
    assert gs<=2998272
    for p in (RESULTS/"audit"/"B").glob("long*.json"):
        a=load(p);state=a["media"]
        assert state["evicted"]>0 and state["differentReread"]>0 and not state["pending"]
        assert abs(a["controlled"]["moved"]-6464)<1e-5
    stress={}
    for arm in ["A","B"]:
        for name in ["fault_10_1_3","pressure_10_1_3","relocate_10_1_3"]:
            m,_,rows=read(RESULTS/arm/name);r=rows[m["prepare"]:]
            media=load(RESULTS/"audit"/arm/(name+".json"))["media"]
            assert all(not x["moved"] for x in r if x["reason"])
            caps=sorted(set(x["cap"] for x in r))
            if name.startswith("pressure"):assert caps==[3000,4500,7168] and r[-1]["cap"]==7168
            if name.startswith("fault"):assert media["late"] and media["invalid"]
            stress[arm+"/"+name]=dict(caps=caps,late=media["late"],invalid=media["invalid"],
                 denied=sum(bool(x["reason"] and x["asked"]) for x in r),moved=sum(x["moved"] for x in r))
    journey={}
    for arm in ["probeA","probeB"]:
        m,t,rows=read(RESULTS/arm/"journey_10_1_3");r=rows[m["prepare"]:]
        audit=load(RESULTS/"audit"/arm/"journey_10_1_3.json")
        assert t["legs"]==3 and audit["media"]["evicted"]>0 and audit["media"]["differentReread"]>0
        assert not audit["media"]["pending"] and min(x["h"] for x in r)==2
        journey[arm]=dict(steps=len(r),distance=audit["controlled"]["moved"],grounds=sum(x["h"]==2 for x in r),
            reverse=sum(x["vx"]<0 for x in r),stationary=sum(not x["asked"] for x in r),
            independent=sum(abs(x["yaw"]-x["heading"])>10 and x["moved"]>0 for x in r),
            peakHeight=max(x["h"] for x in r),holds=audit["controlled"]["withheld"],legs=t["legs"])
    assert (RESULTS/"interactive-disc/session.json").exists()
    controls=load(RESULTS/"controls.json")
    assert controls["B/keyboard-mapped_10_1_3"]["firstMoved"]==controls["B/keyboard-mapped_10_1_3"]["firstWorld"]+1
    for arm,label in [("play","shortreturn_10_1_3"),("terrain12","shortreturn_10_1_0")]:
        r=controls[arm+"/"+label]
        assert r["evictions"]>0 and r["endMetres"]<32 and not r["pending"]
    border=load(RESULTS/"border.json")
    for arm in ("B","sourceA"):
        case=entrances[arm+"/border-q_10_1_3"][0]
        assert case["missing"]==border[arm]["groups"]["visibleMiss"]["frames"]
    save(RESULTS/"checks.json",dict(historical=hist,observers=terrain,entries=entrances,placement=placement,camera=camera,
         ram=mem["play"]["maxProcess"],terrainRam=mem["terrain12"]["maxTerrain"],gs=gs,stress=stress,journey=journey,
         limits=limits,runs=len(measured)))
    print("Acceptance",len(measured),"launches;",len(limits),"scenario-specific findings",limits,flush=True)
if __name__=="__main__":tests()
