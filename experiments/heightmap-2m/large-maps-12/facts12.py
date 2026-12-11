"""A compact projection of the retained evidence for the two human-readable reports."""
from lab12 import *
from reduce12 import stats,dist
import re,math,gzip
from collections import Counter

def facts():
    pairs=load(RESULTS/"pairs.json");mem=load(RESULTS/"memory.json")
    out=dict(pairs={},entries={},gs={},fences={},phases={},motion={},camera={},sites={},boot={},input={},samples={})
    for key,p in pairs.items():
        s=p["stats"];out["pairs"][key]=dict(n=s["service"]["n"],service=s["service"],end=s["end"],interval=s["interval"],lost=p["lost"],
            speed=p["mps"],distance=p["moved"],holds=p["withheld"],means=p["means"],bake=s["bake"]["mean"],align=s["align"]["mean"])
    out["memory"]={k:dict(process=v["maxProcess"],terrain=v["maxTerrain"]) for k,v in mem.items()}
    for p in (RESULTS/"entry").glob("*/*.json"):
        spans=[]
        for w in load(p)["windows"]:
            rec={k:w[k]["atMs"] if w[k] else None for k in ["first","firstHeight","firstContact","firstWorld","enabled","accepted","stableGeometry","stablePhase"]}
            rec.update(i=w["first"]["i"],n=w["all"]["n"],raw=w["all"]["geometric"],visible=w["shown"]["n"],
                passed=w["shown"]["geometric"],full=w["shown"]["fullPhase"],hidden=w["hidden"],
                hiddenService=w.get("preparation",{}).get("service",{}).get("mean"),
                deadline=w["externalDeadline"],firstPage=w["firstInstalled"],stale=w["lateCompletions"])
            spans.append(rec)
        out["entries"][p.parent.name+"/"+p.stem]=spans
    for p in (RESULTS/"observer").glob("*/*.json"):
        o=load(p)
        out["phases"][p.parent.name+"/"+p.stem]=dict(n=o["controlled"],samples=o["observed"],geom=o["geometric"]["passed"],
             full=o["credit"]["passed"],longest=o["credit"].get("longest"),min=o["geometric"]["minimum"],
             installs=o["visitsAtInstallation"],maxY=o["maxY"],maxSeam=o["maxSeam"],native=o["nativeTriangles"])
    for p in (RESULTS/"motion").glob("*/*.json"):out["motion"][p.parent.name+"/"+p.stem]=load(p)["groups"]
    for p in (RESULTS/"camera").glob("*/*.json"):
        o=load(p);out["camera"][p.parent.name+"/"+p.stem]=dict(checked=o["frames"],clipped=o["withinPad"],fullPeak=o["maxImageFraction"],
            foot=o["maxFootError"],root=o["maxRootMetres"],flight=o["minFlyingClearance"])
    for p in (RESULTS/"placement").glob("*/*.json"):
        o=load(p);v=o["visible"];out["sites"][p.parent.name+"/"+p.stem]=dict(n=v.get("sites",0),feet=o["footprintSamples"],
            exposed=o["exposedPoints"],reentry=o["reentries"],span=v.get("span",0),maxError=v.get("maxError"))
    for arm in ["release11","play"]:
        g=(RESULTS/arm/"disc/guest.txt").read_text()
        # The baseline collector predates the mainToFlip prefix, so recover it from the private boot log.
        full=(WORK/"runs"/arm/"disc/emulog.txt").read_text(errors="replace")
        start=re.search(r"H10 mainToFlip=(\d+)",full)
        reveal=re.search(r"H9 reveal frame=(\d+) elapsed=(\d+) heap=(\d+)",g)
        assert start and reveal
        out["boot"][arm]=dict(first=int(start[1])/MS,world=int(reveal[2])/MS,k=int(reveal[1]),heap=int(reveal[3]))
    for p in (RESULTS/"fences").glob("*/*.json"):
        f=load(p);w=f["worst"]
        out["fences"][p.parent.name+"/"+p.stem]=dict(counts=f["counts"],k=w["k"],stage=w["guest"]["step"],
             ee=w["eeMs"],bus=w["busMs"],polls=w["polls"],service=w["guest"]["serviceMs"],end=w["guest"]["endMs"],
             interval=w["guest"]["intervalMs"],atQuarter=w["quarter"],atOne=w["one"],atFive=w["five"],host=f["host"],
             mean=f["guestPlay"]["finishWait"]["mean"],profile=load(RESULTS/p.parent.name/p.stem/"run.json")["profile"])
    movie=load(RESULTS/"gs.json")
    out["gs"]={k:dict(n=int(v["probe"]["nb_frames"]),stride=v["stride"],hidden=len(v["hidden"]),reveal=v["reveals"],sha=v["video"])
               for k,v in movie["captures"].items()}
    out["rgba"]={k:v["commonWorld"] for k,v in movie["comparisons"].items()}
    dense=RESULTS/"B/keyboard-mapped_10_1_3";m,t,r=read(dense)
    thread=json.loads(gzip.decompress((dense/"threads.json.gz").read_bytes()))
    shown=[v for v in r if not v["screen"]&1]
    out["input"]=dict(edges=len(thread["keyboard"]),targets=thread["windows"],travel=sum(v["moved"] for v in r),
        clicks=sorted(set(v["clip"] for v in shown)),ground=sum(v["h"]==2 for v in shown),speedMax=max(math.hypot(v["vx"],v["vz"]) for v in r),
        minH=min(v["h"] for v in shown),maxH=max(v["h"] for v in shown),reversing=sum(v["vx"]<-.1 for v in r),
        firstAfter=next((v["i"] for v in r if v["moved"]),None),
        withheld=sum(bool(v["asked"] and v["reason"]) for v in shown),
        orbit=sum(v["moved"]>0 and abs(v["yaw"]-v["heading"])>10 for v in shown))
    out["discInput"]=load(RESULTS/"interactive-disc/session.json")
    for p in (RESULTS/"audit"/"B").glob("long*.json"):
        a=load(p);out["samples"][p.stem]=dict((k,v) for k,v in a["media"].items() if k!="installations")
    out["checks"]=load(RESULTS/"checks.json")
    out["mainEvents"]=load(RESULTS/"matched-incidents.json")
    save(RESULTS/"facts.json",out)
    return out
if __name__=="__main__":facts()
