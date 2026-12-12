"""Independent cross-totals from the numerical exhibits and private frame receipts."""
from collections import Counter
import csv
import math
from rollup16 import BANDS,QUALIFY,TIMED,plan
from paths16 import *
import sys


def rows(name):
    with (RESULTS/(name+".csv")).open(encoding="utf-8") as f:return list(csv.DictReader(f))


def report(name):
    return read_json(RESULTS/(name+".json"))


def matches():
    raw=rows("matched16")
    points=Counter({key:sum(int(r[key]) for r in raw) for key in ("n","pose","jointCut","jointPlan")})
    data={r["route"]:r for r in rows("routes16")}
    matched=points["jointPlan"]
    assert matched==sum(int(data[k]["n"]) for k in ("world","regular"))
    effects=rows("effect16")
    for test in ("action","sites","triangles"):
        for control in ("dragon","B15"):
            group=[r for r in effects if r["segment"].startswith(test+"/") and r["control"]==control]
            assert sum(int(x["n"]) for x in group)==matched
            mean=sum(int(r["n"])*float(r["serviceDelta_mean"]) for r in group)/matched
            expected=sum(int(data[k]["n"])*(float(data[k]["mean"])-float(data[k]["off" if control=="dragon" else "B15"]))
                         for k in ("world","regular"))/matched
            assert abs(expected-mean)<.000001
    return dict(triplets=len(raw),**points)


def population():
    stats=report("strata16")
    details=report("details16")
    actors={"C16","CX","tripC","returnC"}
    base={"B15","bx15","compareB","tripB","returnB"}
    service=rows("service16");optical=rows("optical16")
    assert len(optical)==len(plan(TIMED))
    assert len(rows("geometry16"))==len(plan(QUALIFY))
    out={}
    for title,arms in (("C16",actors),("B15",base)):
        def selected(r):return r["arm"] in arms and r["parts"]=="3"
        copies=[x for x in optical if selected(x)]
        for label in ("visible","all"):
            seq=[x for x in service if x["population"]==label and selected(x)]
            s=stats[f"{title}-full/{label}"]
            assert len(seq)==len(copies)
            for k in ("n","late","lost","reads","over10"):
                assert sum(int(x[k]) for x in seq)==s[k]
            assert math.isclose(max(float(x["peak"]) for x in seq),s["service"]["peak"],abs_tol=.000001)
            assert math.isclose(sum(int(x["n"])*float(x["mean"]) for x in seq)/s["n"],s["service"]["mean"],abs_tol=.000001)
        totals={k:sum(int(x[k]) for x in copies) for k in
                ("bytes","installedBytes","reads","installs","evictions","lateReads","invalid","cancel","busyUpdates","missingEnd")}
        totals["pendingEnd"]=sum(x["pendingEnd"]!="False" for x in copies)
        totals["faults"]=[r["label"] for r in copies if int(r["invalid"])]
        totals["runs"]=len(copies)
        out[title]=totals
    assert sum(x["dropped"]+x["reduced"] for x in details.values())==0
    switches=sum(d["visibleSwitches"] for d in details.values() if d["arm"] in actors and d["parts"]==3)
    records=report("continuity16")
    assert stats["C16-full/visible"]["n"]==records["rounded"]["live"]==report("clearance16")["visible"]
    assert sum(d["switches"] for d in details.values() if d["arm"] in actors and d["parts"]==3)==records["rounded"]["switches"]
    j=report("spatial16")["motion"]
    return dict(timed=len(optical),geometry=len(plan(QUALIFY)),switches=switched(switches,stats),
                travelAndOptics=out,morph=dict(routes=len(j),matches=sum(v["matched"] for v in j.values()),
                largestAbsDelta=max(v["maxAbsDelta"] for v in j.values())))


def switched(sites,stats):
    return dict(siteEvents=sites,frames=stats["C16-full/lod"]["n"])


def images():
    c=report("contrast16")
    d=rows("depth16");v=rows("linked16")
    link=report("linked16")
    assert sum(x["n"] for x in c["classes"].values())==c["overall"]["n"]==len(rows("switch16"))
    assert len(v)==link["included"]
    assert len(v)+sum(link["excluded"].values())==len([x for x in d if not x["name"].startswith("far")])
    for r in d:
        for stem,k in (("sent","submitted"),("visible","visible")):
            assert sum(int(r[f"{stem}{i}"]) for i in range(3))==int(r[k])
    for r in v:
        assert int(r["visible"])+int(r["zeroPixel"])==int(r["submitted"])
        assert int(r["groups50and3"])<=int(r["groups50"])<=int(r["visibleGroups"])
    for row in rows("range16"):
        assert int(row["codedPixels"])==int(row["completeMaskOverlap"])
        assert int(row["otherChanges"])==sum(int(row[k]) for k in ("singleStep","twoSteps","translucent"))
    assert report("models")["sources"]
    for k,item in report("models")["sources"].items():
        assert (MODELS/k).stat().st_size==item["bytes"] and sha(MODELS/k)==item["sha256"]
    return dict(frames=len(d),pixels=sum(int(x["pixels"]) for x in d),
               mixedExcluded=sum(int(x["blendedExcluded"]) for x in d),linked=len(v),switchPairs=c["overall"]["n"],
               linkedSums={k:sum(int(x[k]) for x in v) for k in
                  ("submitted","visible","zeroPixel","totalTriangles","zeroPixelTriangles","groups50and3")},
               artInputs=len(report("models")["sources"]))


def movies(check_runs):
    files={};exposures=0;paired=0;count=0
    launches=report("RUNS") if check_runs else None
    for p in (RESULTS/"films16").glob("*.json"):
        x=read_json(p)
        assert not x["mismatchedFrames"]
        n=x["lastExclusive"]-x["first"]
        exposures+=n;count+=1
        if len(x["arms"])==2:paired+=n
        for arm,digest in x["input"].items():
            if launches:assert launches[arm+"/"+x["label"]]["gs"]["raw"]==digest
        for name,f in x["files"].items():
            assert int(f["nb_read_frames"])==n and name not in files
            assert sha(OUT/"media"/name)==f["sha256"]
            files[name]=dict(**f,arm=x["arms"] if f["width"]==896 else x["arms"][-1:],
                            route=x["route"],start=x["first"]*x["step"],stride=x["step"])
    assert count==9 and len(files)==13
    return dict(distinctSteps=exposures,matchedPairs=paired,routes=count,files=files)


def budget():
    m=report("memory16")
    totals=m["totals"]
    rows_by_arm=Counter()
    for r in rows("memory16"):
        rows_by_arm[r["arm"]]+=1
        assert int(r["loaded"])+int(r["heap"])+int(r["stackReserved"])==int(r["process"])
        assert int(r["process"])<=m["arms"][r["arm"]]["maxProcess"]
        if r["terrain"]:
            assert sum(int(r[k]) for k in ("terrainBss","linked","base","shared","terrainHeap"))==int(r["terrain"])
    assert rows_by_arm==Counter(a for _,a,l in plan(("memory",)))
    peak=m["arms"]["minC"]["boundedProcess"]
    assert totals["eeBound"]==peak and totals["eeSpare"]+peak==totals["baseLimit"]+totals["eeIncrementLimit"]
    assert totals["vsFresh"]==peak-m["arms"]["minB"]["maxProcess"]
    assert totals["terrainLimit"]-totals["terrain"]==totals["terrainSpare"]
    assert totals["gsStages"]["terrain"]+totals["gsStages"]["actorIncrement"]+m["pieces"]["texture"]==totals["gs"]
    g=m["scene"]["minC"]
    assert g["library"]==sum(m["pieces"].values()) and g["loaded"]==g["library"]+g["sceneStruct"]+g["otherLoaded"]
    assert g["sceneStruct"]==sum(g[k] for k in ("sceneOther","villageStream","actorStream"))
    assert g["villageStream"]==g["streamOverhead"]+g["vertexStreams"]
    search=report("reachBound16")["base"]
    assert search["closed"] and search["upper"]<=g["capacity"]
    assert min(totals["eeSpare"],totals["terrainSpare"],totals["gsLimit"]-totals["gs"])>=0
    return dict(arms=rows_by_arm,process=peak,terrain=totals["terrain"],gs=totals["gs"],capacity=g["capacity"])


def views():
    frames=rows("coverFrames16")
    cover=report("cover16")
    assert len(frames)==cover["matched"]
    for k,n in cover["observations"].items():assert sum(int(f[k]) for f in frames)==n
    rays=rows("coverRays16")
    groups=Counter((r["category"],r["result"]) for r in rays)
    assert groups==Counter({(a,b):n for a,items in cover["classes"].items() for b,n in items.items()})
    count=0
    for p in (OUT/"media").rglob("*.png"):
        assert not p.is_symlink()
        count+=1
    def photo(p):
        dest=OUT/"media"/p["name"]
        assert dest.resolve().is_relative_to((OUT/"media").resolve())
        assert sha(dest)==p["sha256"]
    for p in report("contrast16")["photos"]:photo(p)
    for probe in report("edge16"):
        for p in probe["photos"]:photo(p)
    for mode in ("ranges","forced"):
        for case in report("readable16")[mode]:
            for f in case["frames"].values():photo(f["photo"])
    for p in (RESULTS/"films16").glob("*.json"):
        for frame in read_json(p)["images"]:
            for f in frame["frames"].values():photo(f)
    return dict(withoutActor=len(frames),probes=len(rays),nativePNG=count)


def topology():
    runs=report("boundTopology16")
    audit=report("audit16")
    launches=report("RUNS")
    assert set(runs)=={a+"/"+l for _,a,l in plan(("proof",))}
    table=rows("topology16")
    by_key={(t["arm"]+"/"+t["label"],int(t["k"])):t for t in table}
    assert len(table)==len(by_key)
    proof=Counter(runs=len(runs))
    pressure=distinct=0
    for name,r in runs.items():
        p=RESULTS/name
        raw=launches[name]["files"]
        assert r["trace"]==sha(p/"H6.bin.gz")==raw["H6.bin.gz"]["sha256"]
        assert r["xyz"]==sha(p/"H6.xyz.gz")==raw["H6.xyz.gz"]["sha256"]
        assert r["quality"]==sha(RESULTS/"quality13"/(name+".json"))
        assert r["guestTriangles"]==sum(s["submitted"] for s in r["steps"])
        proof.update(guestTriangles=r["guestTriangles"])
        for s in r["steps"]:
            row=by_key.pop((name,s["k"]))
            for k in ("pairs","triangles","boundary"):assert int(row[k])==s[k]
            assert float(row["areaError"])==s["areaError"]==0 and s["maxGuestY"]<=.0001
            assert float(row["maxY"])==round(s["maxY"],7) and s["maxY"]<=.001
            assert 2*s["pairs"]+s["boundary"]==3*s["triangles"]
            assert s["submitted"]<=s["cap"]
            proof.update(topologyFrames=1,triangles=s["triangles"],edgePairs=s["pairs"],boundary=s["boundary"])
            if s["pressure"]:
                pressure+=1
                distinct+=s["gridXYZ"]!=s["uncappedXYZ"]
    assert not by_key and dict(proof)==audit["proof"]
    return dict(**proof,pressure=pressure,differentWithoutCap=distinct)


def repetitions():
    reruns=rows("recoveredRuns16")
    points=rows("recoveredSteps16")
    events={(i["arm"],i["label"],i["k"]) for i in rows("waits16")
            if i["arm"] in {"C16","CX","tripC","returnC"} and i["parts"]=="3" and i["phase"]=="visible"}
    checked=same=outside=village=0
    assert len({(i["arm"],i["label"]) for i in reruns})==len(reruns)
    for p in points:
        if (p["arm"],p["label"],p["k"]) not in events:continue
        checked+=1
        if p["sameCutPoseAndBuildings"]!="True":continue
        same+=1
        for suffix in ("","Repeated"):
            assert int(p["serviceTicks"+suffix])==int(p["alignTicks"+suffix])+int(p["outsideAlignTicks"+suffix])
        outside+=int(p["outsideAlignTicks"]==p["outsideAlignTicksRepeated"])
        village+=int(p["villagesTicks"]==p["villagesTicksRepeated"])
    return dict(runs=len(reruns),originalIncidents=len(events),replayed=checked,
                matched=same,identicalOutsideAlign=outside,identicalVillage=village,
                **{v:sum(int(r[v]) for r in reruns) for v in ("count","late","lost")})


def check_all():
    r=report("RUNS")
    for row in rows("readable16"):
        checkpoint=next(q for q in rows("range16") if math.isclose(float(row["metres"]),float(q["metres"])))
        assert row["marketVisible"]==checkpoint["objects"] and row["marketPixels"]==checkpoint["pixels"]
    for group,a,l in plan(TIMED):
        config=r[a+"/"+l]["configuration"]
        assert not int(config.split()[-1]) and "gs" not in r[a+"/"+l]
    for group,a,l in plan(("memory",)):
        b=read_json(RESULTS/a/"build.json")
        assert b["logger"]==0 and not b["validation"] and a+"/"+l in r
    s=report("SOURCES")
    rec=report("rebuild16")
    portable=report("portable16")
    assert rec["receipt"]["disc"]==portable["artifacts"]["disc"]==s["disc"]["sha256"]
    assert rec["standalone"]["disc"]==s["disc"]["sha256"]
    assert rec["receipt"]["programs"]=={k:v["elf"] for k,v in s["builds"].items()}
    assert rec["standalone"]["hostfs"] is False and rec["standalone"]["override"] is False
    return dict(builds=len(s["builds"]),launches=len(r),frames=sum(d.get("gs",{}).get("frames",0) for d in r.values()),
        interrupted=len(report("INTERRUPTED")),memory=len(rows("memory16")),recoveryDisc=s["disc"]["sha256"],
        matched=matches(),population=population(),images=images(),movies=movies(True),
        budget=budget(),views=views(),repetitions=repetitions(),topology=topology())


if __name__=="__main__":
    if "--partial" in sys.argv:
        print(matches(),population(),images(),movies(False)["matchedPairs"],flush=True)
    else:
        results=check_all()
        save_json(RESULTS/"checks16.json",results)
        print({k:v for k,v in results.items() if not isinstance(v,dict)},flush=True)
