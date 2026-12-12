"""Account for complete PLAY, the inherited terrain charge and the GS peak separately."""
from rollup16 import *

STACK=131072
NET=20*1024**2
RESERVE=8*1024**2
ALLOW=256*1024
PRIOR=6340608
SHARED=1710638
GS=4*1024**2


def memory():
    bands=defaultdict(dict)
    for _,a,l in plan(("memory",)):
        path=RESULTS/a/l
        b=read_json(path.parent/"build.json")
        assert b["logger"]==0 and not b["validation"]
        sizes=read_json(path.parent/"map.json")["sizes"]
        summary=read_json(path/"summary.json")
        m,t,stat=(summary[k] for k in ("meta","tail","record"))
        assert not stat["capacity"] and t["stack"]<STACK
        heap=t["heap"]
        item=dict(parts=int(l[-1]),loaded=sizes["loaded"],heap=heap,stackReserved=STACK,stack=t["stack"],
            process=sizes["loaded"]+heap+STACK,initial=m["initialHeap"],renderer=m["rendererHeap"],
            material=m["materialHeap"],ready=m["readyHeap"],extra=heap-m["readyHeap"],
            simultaneousUpdates=stat["concurrent"],simultaneousPeak=stat["concurrentPeak"],
            joined=stat["joinedPeak"],peakK=stat["highStep"],bss=sizes["bss"],linked=sizes["linked"],base=sizes["base"])
        if a.startswith("bare"):
            item.update(terrainBss=sizes["bss"]-m["view"]-m["pipe"],shared=SHARED,terrainHeap=heap-m["rendererHeap"])
            item["terrain"]=sum(item[k] for k in ("terrainBss","linked","base","shared","terrainHeap"))
        bands[a][l]=item
    data={}
    for arm,runs in bands.items():
        worst=max(runs,key=lambda name:runs[name]["process"])
        data[arm]=dict(runs=runs,peakRun=worst,maxProcess=runs[worst]["process"],maxTerrain=max(v.get("terrain",0) for v in runs.values()))
    for normal,extended in (("minC","minCX"),("bareB","bareBX")):
        main=data[normal];key=main["peakRun"];item=main["runs"][key]
        ext=data[extended]["runs"].values()
        h=max(max(r["heap"] for r in ext),max(r["ready"] for r in main["runs"].values())+max(r["extra"] for r in ext))
        main["boundedHeap"]=max(item["heap"],h)
        main["boundedProcess"]=item["loaded"]+STACK+main["boundedHeap"]
        if normal=="bareB":main["boundedTerrain"]=max(main["maxTerrain"],item["terrain"]-item["heap"]+h)
    # Hooked-up scene memory lives inside the loaded image. Show components only
    # as a decomposition of that amount. Renderer, timer and system allocations
    # already contribute to the high-water mark.
    scene={}
    for a in ("minB","minC"):
        sizes=read_json(RESULTS/a/"map.json")["sizes"]
        name=next(l for l in data[a]["runs"] if l.startswith("start") and l.endswith("_3"))
        guest=(RESULTS/a/name/"guest.txt").read_text(errors="replace")
        g=re.search(r"parts=3 policy=\d+ library=(\d+) scene=(\d+) heap=(\d+) permanent=(\d+)",guest)
        lib,buffer,init,gs=map(int,g.groups())
        scene[a]=dict(library=lib,sceneStruct=buffer,preRenderer=gs,loaded=sizes["loaded"],bss=sizes["bss"],
                      otherLoaded=sizes["loaded"]-lib-buffer,initHeap=init)
    # The filtered guest log retains H9, the raw log contains the stream sizes.
    layouts=set()
    for label in data["minC"]["runs"]:
        raw=(WORK/"runs/minC"/label/"emulog.txt").read_text(errors="replace")
        match=re.search(r"H16 init=\d+ actor=(\d+) village=(\d+) cap=(\d+) groups=(\d+) sites=(\d+)",raw)
        layouts.add(tuple(map(int,match.groups())))
    actor,village,limit,groups,sites=layouts.pop()
    assert not layouts
    coords=limit*3*2*16
    scene["minC"].update(actorStream=actor,villageStream=village,capacity=limit,groups=groups,sites=sites,
        vertexStreams=coords,streamOverhead=village-coords,sceneOther=scene["minC"]["sceneStruct"]-actor-village)
    vram={}
    for p in RESULTS.glob("*/*/guest.txt"):
        if not (p.parent/"run.json").is_file():continue
        arm,label=p.parent.parts[-2:]
        values=list(map(int,re.findall(r"\b(?:vram|gs)=(\d+)",p.read_text(errors="replace"))))
        rec=RESULTS/"timing14"/arm/(label+".json")
        if rec.exists():values.append(read_json(rec)["vram"])
        if values:vram[arm+"/"+label]=max(values)
    peaks={arm:max(v for k,v in vram.items() if k.startswith(arm+"/")) for arm in ("minB","minC","minCX","C16","CX")}
    v=max(peaks[k] for k in ("minC","minCX","C16","CX"))
    # The old stripped control leaves vram at zero. Use the scene executable
    # with zero active parts to observe actual terrain allocator usage.
    terrainGS=max(val for key,val in vram.items() if key.startswith("C16/") and key.endswith("_0"))
    actorGS=max(val for key,val in vram.items() if key.startswith("minC/") and key.endswith("_1"))
    g=read_json(RESULTS/"catalogues/anchored.json")
    assert len(g["groups"])==groups and len(g["sites"])==sites
    assert 0<terrainGS<actorGS<v and v-actorGS==g["pieces"]["texture"]
    stages=dict(fixed=scene["minC"]["preRenderer"],terrain=terrainGS,withActor=actorGS,
                actorIncrement=actorGS-terrainGS,villageIncrement=v-actorGS)
    assert sum(g["pieces"].values())==scene["minC"]["library"]
    t=data["bareB"]["boundedTerrain"];p=data["minC"]["boundedProcess"]
    evidence=dict(baseLimit=PRIOR,eeIncrementLimit=ALLOW,eeLimit=PRIOR+ALLOW,eeBound=p,
        eeIncrement=p-PRIOR,vsFresh=p-data["minB"]["maxProcess"],eeSpare=PRIOR+ALLOW-p,
        net=NET,reserve=RESERVE,netRemaining=NET-p,terrain=t,terrainLimit=4499327,terrainSpare=4499327-t,
        gs=v,gsLimit=2998272,gsIncrement=v-2998272,gsRemaining=GS-v,peakVRAM=peaks,gsStages=stages)
    save_json(RESULTS/"vram16.json",vram)
    save_json(RESULTS/"memory16.json",dict(totals=evidence,scene=scene,pieces=g["pieces"],arms=data))
    series(RESULTS/"memory16.csv",[dict(arm=a,label=l,**v) for a,g in bands.items() for l,v in g.items()])
    print("Ledger",evidence,scene,flush=True)
    for a,m in data.items():print(a,len(m["runs"]),m["peakRun"],m["maxProcess"],m.get("boundedProcess"))
    return evidence


if __name__=="__main__":memory()
