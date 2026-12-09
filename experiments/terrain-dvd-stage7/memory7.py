"""Disjoint ELF ownership and same-executable, same-camera process deltas."""
import inspect
import os
from pathlib import Path
import sys
from read7 import CAM, MS, quant, unpack, portable, write_csv
sys.path.insert(0,str(portable.EXPERIMENT/"stage2ram"))
import ledger

CACHE="top aux grave table retained boxes stamps scratch crossSlots crossBounds".split()
ARENA=3<<20
INDEX=1365*80


def symbols(work,identity,out):
    elf=work/identity["build"]/"bin/t2m.elf.sym"
    manifest=portable.read(elf.parents[1]/"manifest.json")
    assert portable.sha(elf)==manifest["symbols_sha256"] and identity["elf"]==manifest["elf_sha256"]
    nm=Path(os.environ["NM"]) if os.environ.get("NM") else Path(os.environ["PS2DEV"])/"ee/bin/mips64r5900el-ps2-elf-nm.exe"
    src=inspect.getsource(ledger.symbols)
    src=src.replace('"regular_dvd::"', '"regular_dvd::","terrain_scheduler::","planner_counts::","s6::warm(","streamCopy7(","prebakeBag("')
    src=src.replace('elif not code and ("qcache::"', 'elif not code and ("s6::" in base or "qcache::"')
    src=src.replace("        else:continue", """        elif any(k in base for k in ("Tyra::StaPip","Tyra::Stapip","Tyra::CrossPass","Tyra::Vif1Queue")):
            group="shared renderer text" if code else "shared renderer static"
        else:continue""")
    ns=dict(ledger.__dict__);exec(src,ns)
    total=ns["symbols"](elf,out,nm)
    stat=sum(x for k,x in total.items() if "observer" not in k and "benchmark" not in k and "shared" not in k)
    return total,stat,manifest["symbols_sha256"]


def measure(work,arm,route):
    out=work/"memory"/arm/route;out.mkdir(parents=True,exist_ok=True)
    root=work/"runs"
    zero=root/f"{arm}-{route}-zero-1-1"
    identity=portable.read(zero/"identity.json")
    total,stat,sym=symbols(work,identity,out)
    zh,zr,zm,*_=unpack(zero/route)
    assert zh["noTerrain"] and not zh["probe"] and not zh["pixels"]
    entries=[]
    for path in sorted(root.glob(f"{arm}-{route}-light-1-*")):
        run=portable.read(path/"identity.json")
        assert run["elf"]==identity["elf"] and run["linked"]==identity["linked"]
        h,rs,mm,*_=unpack(path/route)
        assert not h["noTerrain"] and not h["probe"] and not h["pixels"] and h["size"]==zh["size"]
        assert len(zr)==len(rs) and all(all(r[k]==z[k] for k in CAM) for z,r in zip(zr,rs))
        samples=[]
        for r,z in zip(mm,zm,strict=True):
            f=r["frame"];assert f==z["frame"]
            delta=r["heap"]-z["heap"]
            cache=sum(r[k]-z[k] for k in CACHE)
            residual=delta-ARENA-INDEX-cache
            samples.append(dict(**r,zeroHeap=z["heap"],zeroRAM=z["ram"],heapDelta=delta,
                                headroomLoss=z["ram"]-r["ram"],cacheDelta=cache,residual=residual,
                                terrain=stat+delta,withObservedStack=stat+delta+r["stack"],
                                noncontiguous=r["freeArena"]-r["largest"],processReserved=r["heap"]+r["free"],
                                zeroReserved=z["heap"]+z["free"],
                                terrainReserved=stat+r["heap"]+r["free"]-z["heap"]-z["free"]+r["stack"]))
        write_csv(out/(path.name+".csv.gz"),samples)
        delta=[(r["work"]-z["work"])/MS for z,r in zip(zr[1:],rs[1:])]
        high=max(samples,key=lambda r:r["terrain"])
        assert 0<=total["Store"]-h["store"]<=8 and h["store"]>=h["slots"]+2*65536
        peaks={k:max(r[k] for r in samples) for k in samples[0]}
        end=[r for r in samples if (r["frame"]+1)%3660==0 or r["frame"]+1==len(rs)]
        entries.append(dict(label=path.name,symbols=total,elf=run["elf"],symSHA256=sym,static=stat,
                      storeBreakdown=dict(slotsWithGrids=h["slots"],twoPages=131072,
                                          rest=h["store"]-h["slots"]-131072),
                      arena=ARENA,index=INDEX,observer=h["size"],samples=len(samples),peak=high,peaks=peaks,
                      end=end,highHeap=h["maxHeap"],zeroHighHeap=zh["maxHeap"],minZeroHeap=min(z["heap"] for z in zm),
                      conservativeFootprint=stat+h["maxHeap"]-min(z["heap"] for z in zm)+peaks["stack"],
                      pairedWatermark=stat+max(r["heapHigh"]-z["heapHigh"] for r,z in zip(rs,zr))+peaks["stack"],
                      reservedPeak=max(samples,key=lambda r:r["terrainReserved"]),
                      headroomError=max(abs(r["heapDelta"]-r["headroomLoss"]) for r in samples),
                      highestGeometryRetired=max(r["retired"] for r in rs),highestGeometryLive=max(r["live"] for r in rs),
                      releaseFrames=sum(r["retired"]>0 for r in rs),
                      incrementalWork=quant(delta),zeroWork=quant([r["work"]/MS for r in zr[1:]])))
        print(path.name,stat,high["terrain"],peaks["withObservedStack"],entries[-1]["conservativeFootprint"],
              entries[-1]["headroomError"],[r["terrain"] for r in end],flush=True)
    portable.write(out/"ledger.json",entries)
    return entries


if __name__=="__main__":
    w=Path(sys.argv[1]).resolve()
    for path in (w/"runs").glob("*-zero-1-1"):
        arm,route=path.name.split("-")[:2]
        if (not sys.argv[2:] or arm in sys.argv[2:]) and (path/route/"guest/run.json").exists():measure(w,arm,route)
