"""Classify post-start quiet frame time, reversal geometry, I/O and spike causes."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import numpy as np

def stats(x):
    return dict(zip(("p50","p95","p99","p999","max"),map(float,np.percentile(x,[50,95,99,99.9,100]))))

def analyze(run):
    with gzip.open(run/"guest/frames.csv.gz","rt") as f:
        names=next(f).strip().split(",")
        rows=np.loadtxt(f,delimiter=",",dtype=np.int64,ndmin=2)
    cols={name:rows[:,i] for i,name in enumerate(names)}
    for prefix in ("clock_period","clock_loop","clock_update","clock_settle","clock_end","clock_submit","clock_cull","clock_stall",
                   "q_select","q_prepare","q_submit","q_decode","q_ioTicks"):
        cols[prefix]=cols[prefix]/294912
    timings={k:stats(values[1:]) for k,values in cols.items() if k.startswith("clock_") and k in names[:8] or k in ("q_select","q_prepare","q_submit","q_decode")}
    def row(i):
        return dict(frame=int(i), **{k:float(cols[k][i]) for k in ("clock_loop","clock_end","clock_update","clock_settle","clock_stall","clock_submit","clock_cull","q_select","q_prepare","q_submit","q_ioTicks")},
                    submittedRecords=int(cols["clock_records"][i]), submittedBags=int(cols["clock_bags"][i]),
                    surfaceTriangles=int(cols["q_records"][i]//3 if run.name.startswith("Q4") else sum(cols[f"clock_stride{s}"][i]*(512//(s*s)) for s in (1,2,4))),
                    qRecords=int(cols["q_records"][i]),qBags=int(cols["q_bags"][i]),qReadBytes=int(cols["q_readBytes"][i]),qDrawHash=int(cols["q_drawHash"][i]))
    over=np.flatnonzero(cols["clock_loop"][1:]>10)+1
    worst=np.argsort(cols["clock_loop"][1:])[-12:][::-1]+1
    boot=json.loads((run/"guest/run.json").read_text())
    pilot=json.loads((run/"guest/pilot-summary.json").read_text())
    assert boot["passed"] and not boot["hostfs"] and boot["pine_entry"]["matches_elf"]
    assert pilot["header"]["dropped"]==0 and pilot["header"]["lostMemory"]==0 and len(rows)==pilot["header"]["rows"]
    log=(run/"guest/emulog.txt").read_text(errors="replace")
    names=("FRAMEARENA frames=","NATIVEVIF frames=","ORDEREDFRAME frames=","FRAMEPIPELINE starts=")
    eps=[len(z) for z in np.split(over,np.flatnonzero(np.diff(over)>1)+1) if len(z)]
    return dict(frames=len(rows),elf=boot["embedded_elf"]["sha256"],iso=boot["image_sha256"],bootMs=pilot["boot_ms"],frame0=row(0),
        finalDrainMs=pilot["drain_ms"],timingMs=timings,over10Frames=over.tolist(),over10=int(len(over)),longestOver10=max(eps,default=0),
        over10AtMultiple120=int(sum((over+1)%120==0)),frame119Modulo120=stats(cols["clock_end"][119::120]),
        endFrameP99OtherFrames=stats(cols["clock_end"][1:][(np.arange(1,len(rows))+1)%120!=0]),top12=[row(i) for i in worst],
        turn={str(i):row(i) for i in (1188,1980)},demandReadBytes=int(sum(cols["q_readBytes"])),expandedInputBytes=int(sum(cols["q_usedBytes"])),
        totalGuestPeriodSec=float(sum(cols["clock_period"][1:])/1000),peakQRecords=int(max(cols["q_records"])),
        peakSubmittedRecords=int(max(cols["clock_records"])),logLineCounts={k:log.count(k) for k in names},freeEEKiB=pilot["free_ee_min_kib"],
        totalIOCalls=int(sum(cols["q_realReads"])),completedGeometry=int(sum(cols["q_geometryDone"])),splits=int(sum(cols["q_splits"])),merges=int(sum(cols["q_merges"])),ioMs=stats(cols["q_ioTicks"][cols["q_ioTicks"]>0]) if any(cols["q_ioTicks"]>0) else None,
        note="Original native clock counters retain the drawn records for A. Q rows contain the terrain submit counters for Q.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args()
    result={r.name:analyze(r) for r in sorted(a.runs.iterdir()) if (r/"guest/pilot-summary.json").exists()}
    a.out.write_text(json.dumps(result,indent=2)+"\n")
    for key,v in result.items():
        print(key,v["frames"],v["timingMs"]["clock_loop"],v["over10"],[v["turn"][str(i)]["clock_loop"] for i in (1188,1980)])
