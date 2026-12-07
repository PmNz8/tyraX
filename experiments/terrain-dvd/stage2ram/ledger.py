"""Reconcile sampled Q/no-terrain EE headroom and the original StaPip allocations."""
import argparse,csv,gzip,hashlib,json,os,re,subprocess
from pathlib import Path

MIB=1024**2
ROLES="activeBytes pinnedBytes incomingBytes cachedBytes protectedBytes".split()
HEAP="bakedActive bakedAux bakedRetiredUsable retained bounds stampStorage scratch tableStorage crossingSlots crossingBounds".split()
PEAKS="bakedActive bakedAux bakedRetiredUsable bakedRetiredEntries retained bounds terrainBounds stampStorage scratch tableStorage crossingSlots crossingBounds terrainBaked live retired ready slotUse heldBytes waitingBytes biggestFree totalFree freeSpans arenaHigh evictions refusals arenaOverhead".split()
def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def frames(case):
    with gzip.open(case/"guest/cache-frames.csv.gz","rt") as f:return {int(r["frame"]):{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)}
def writecsv(file,rows):
    with (gzip.open(file,"wt",newline="") if file.suffix==".gz" else file.open("w",newline="")) as f:
        out=csv.DictWriter(f,fieldnames=rows[0]);out.writeheader();out.writerows(rows)
def symbols(elf,out,nm):
    listing=subprocess.check_output([nm,"-C","-S","--size-sort","--defined-only",elf]).decode(errors="replace")
    rx=re.compile(r"^([0-9a-fA-F]+) +([0-9a-fA-F]+) +(\w) +(.+)$")
    rows=[]
    for line in listing.splitlines():
        m=rx.match(line)
        if not m:continue
        addr,size,typ,name=m.groups(); addr=int(addr,16);size=int(size,16)
        base=name.removeprefix("guard variable for ")
        code=typ.lower() in ("w","t")
        if name=="T2m::HM_0_HEIGHTS":group="collision"
        elif not code and "qregular::" in base:group="edge and strip templates"
        elif not code and base=="qdvd_game::store":group="Store"
        elif not code and any(k in base for k in ("qdvd_game::","qregular::","qdvd::","regular_dvd::")):group="other Q static"
        elif code and any(k in base for k in ("qdvd_game::","qregular::","qdvd::","regular_dvd::","T2m::TerrainGame::renderTerrain(","T2m::TerrainGame::resetTerrainChunks(","T2m::TerrainGame::updateTerrainChunks(","T2m::TerrainGame::settleTerrainChunks(","T2m::TerrainGame::loop(","T2m::terrainHeightAtScene(")):group="Q and enclosing generated text"
        elif not code and ("qcache::" in base or base.startswith("qcache_")):group="cache observer static"
        elif not code and "terrain_stage2::" in base:group="inherited benchmark static"
        else:continue
        if size:rows.append(dict(address=addr,bytes=size,kind=typ,name=name,group=group))
    rows.sort(key=lambda r:(r["address"],-r["bytes"],r["name"]))
    seen=0;total={}
    for s in rows:
        stop=s["address"]+s["bytes"]
        n=max(0,stop-max(s["address"],seen))
        seen=max(seen,stop)
        s["disjointBytes"]=n
        total[s["group"]]=total.get(s["group"],0)+n
    writecsv(out/"symbols.csv",rows)
    assert total["collision"]==513**2*4 and total["Store"]>200000 and total["edge and strip templates"]>50000
    return total
def paired(a):
    a.out.mkdir(parents=True,exist_ok=True)
    total=symbols(a.elf,a.out,a.nm)
    stat=sum(total[k] for k in ("collision","edge and strip templates","Store","other Q static","Q and enclosing generated text"))
    monitors=total["cache observer static"]+total["inherited benchmark static"]
    ledger={}
    zero=frames(a.runs/"long-zero")
    for arm in ("long-list","long-strip"):
        rs=frames(a.runs/arm)
        assert rs.keys()==zero.keys() and list(rs)[-1]==29459
        manifest=json.loads((a.runs/arm/"guest/run.json").read_text())
        other=json.loads((a.runs/"long-zero/guest/run.json").read_text())
        header=json.loads((a.runs/arm/"guest/cache-summary.json").read_text())["header"]
        assert header==json.loads((a.runs/"long-zero/guest/cache-summary.json").read_text())["header"]
        assert manifest["embedded_elf"]==other["embedded_elf"] and manifest["passed"] and other["passed"]
        rows=[]
        for f,r in rs.items():
            z=zero[f]
            assert r["heapUsed"]-z["heapUsed"]==z["freeEE"]-r["freeEE"] or abs((r["heapUsed"]-z["heapUsed"])-(z["freeEE"]-r["freeEE"]))<=16
            assert sum(r[k] for k in ROLES)==r["live"] and r["live"]+r["totalFree"]==3145728
            assert r["slotUse"]<=64 and r["arenaHigh"]<=3145728
            delta=r["heapUsed"]-z["heapUsed"]
            cache=r["measuredCacheHeap"]-z["measuredCacheHeap"]
            terrain=stat+delta
            rows.append(dict(frame=f,stage=r["stage"],cycle=r["cycle"],lap=r["lap"],freeEE=r["freeEE"],zeroFreeEE=z["freeEE"],freeGS=r["freeGS"],heapUsed=r["heapUsed"],zeroHeapUsed=z["heapUsed"],deltaHeap=delta,deltaFree=z["freeEE"]-r["freeEE"],staticTerrain=stat,fullTerrain=terrain,cacheDelta=cache,allocatedGeometry=3145728,allocatedCatalogue=109200,unclassifiedHeap=delta-cache-3145728-109200,residualEE=32*MIB-r["freeEE"]-terrain-header["loggerBytes"]-64-monitors,**{k:r[k] for k in ROLES+PEAKS+["effectiveTris","records","drawHash","submittedBags","packages"]}))
        writecsv(a.out/(arm+"-ledger.csv.gz"),rows)
        indexed={x["frame"]:x for x in rows}
        base=rows[1:]
        peaks={k:max(rows,key=lambda x:x[k])["frame"] for k in PEAKS+["fullTerrain"]}
        ends=[5009,9779,14549,19319,24089,28859,29459]
        def obs(frame):
            r=rs[frame]; z=zero[frame];return dict(ledger=indexed[frame],cache={k:r[k] for k in HEAP},zeroCache={k:z[k] for k in HEAP},bakedHits=r["bakedHits"],bakedBuilds=r["bakedBuilds"],bboxHits=r["terrainBBoxHits"],bboxMisses=r["terrainBBoxMisses"],kicks=r["kicks"],parserErrors=r["parserErrors"])
        ledger[arm]=dict(elf=manifest["embedded_elf"],header=header,chargedSymbols=total,totalStatic=stat,minFreeEE=min(x["freeEE"] for x in rows),minFreeGS=min(x["freeGS"] for x in rows),maxTerrain=max(x["fullTerrain"] for x in rows),peak=obs(peaks["fullTerrain"]),componentPeakFrames=peaks,cycleEnds=[indexed[f] for f in ends],turns={f:obs(f) for f in (1188,1980)},samples=len(rows),loggerBytes=header["loggerBytes"],symbolFileSha=digest(a.elf),matchedFreeEEUncertainty=max(abs(x["deltaHeap"]-x["deltaFree"]) for x in rows))
    (a.out/"paired.json").write_text(json.dumps(ledger,indent=2)+"\n")
    return ledger

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("runs","elf","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--nm",type=Path,default=Path(os.environ.get("NM") or Path(os.environ.get("PS2DEV") or Path(os.environ["LOCALAPPDATA"])/"tyra-editor/toolchain/ps2dev")/"ee/bin/mips64r5900el-ps2-elf-nm.exe"))
    paired(p.parse_args())
