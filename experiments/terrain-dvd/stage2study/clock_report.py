"""Summarize every frame-indexed or paced capture, retaining startup separately."""
import argparse,csv,gzip,itertools,json
from pathlib import Path
import numpy as np
HZ=294912.0

def read_frames(path):
    with gzip.open(path,"rt") as f:
        names=f.readline().strip().split(",")
        rows=np.loadtxt(f,delimiter=",",dtype=np.int64,ndmin=2)
    return rows.view([(k,np.int64) for k in names]).reshape(-1)

def stats(x):
    return dict(mean=float(np.mean(x)),**dict(zip(("p50","p95","p99","p999","max"),map(float,np.percentile(x,[50,95,99,99.9,100])))))

def streak(b):
    groups=[len(list(v)) for flag,v in itertools.groupby(map(bool,b)) if flag]
    return dict(frames=sum(groups),runs=len(groups),longest=max(groups,default=0))

def compare(path):
    rows=read_frames(path/"guest/frames.csv.gz")
    n=len(rows)
    assert np.array_equal(rows["clock_index"],np.arange(n))
    def frame(i):
        r=rows[i]
        return dict(frame=i,workMs=r["clock_loop"]/HZ,endMs=r["clock_end"]/HZ,selectMs=r["q_select"]/HZ,
                    prepareMs=r["q_prepare"]/HZ,records=int(r["q_records"]),bags=int(r["q_bags"]),
                    surfaceCounter=int(r["clock_stride1"]),packagesCounter=int(r["clock_stride2"]),drawHash=int(r["q_drawHash"]))
    clock={col:stats(rows[col][1:]/HZ) for col in ("clock_period","clock_loop","clock_update","clock_end",
              "clock_stall","q_select","q_prepare","q_decode","q_maxAtom","q_submit")}
    clock["loopLessRecordedStall"]=stats((rows["clock_loop"][1:]-rows["clock_stall"][1:])/HZ)
    pilot=json.loads((path/"guest/pilot-summary.json").read_text())
    loop=rows["clock_loop"][1:]/HZ
    qcfg=(path/"QTEST.CFG").read_text().split()
    return dict(rows=n,elf=pilot["elf_sha256"],iso=pilot["iso_sha256"],startup=frame(0),bootMs=pilot["boot_ms"],
                finalDrainMs=pilot["drain_ms"],logger=pilot["header"]["logBytes"],clock=clock,
                over10=streak(loop>10),over16_67=streak(loop>16.67),
                atVifCadence=int(np.sum(((np.arange(1,n)+1)%120==0)&(loop>10))),
                periodOver1_5=streak(rows["clock_period"][1:]/HZ>=1500/59.94),
                maxFrame=frame(1+np.argmax(loop).item()),turns=[frame(i) for i in [1188,1980] if i<n],
                peakRecords=int(rows["q_records"].max()),peakSurface=int(rows["clock_stride1"].max()),
                peakBags=int(rows["q_bags"].max()),peakPackages=int(rows["clock_stride2"].max()),
                surfaceOverCap=int(np.sum(rows["clock_stride1"]>int(qcfg[1]))),
                allCounters={k:int(rows[k].sum()) for k in ("q_readBytes","q_usedBytes","q_realReads","q_cacheHits","q_splits","q_merges","q_cancels","q_blockedRam","q_overTime","q_geometryDone","q_denied")},
                minFreeEEKiB=pilot["free_ee_min_kib"],minFreeGS=pilot["free_gs_min_bytes"],qcfg=qcfg)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    summary={p.parent.parent.name:compare(p.parent.parent) for p in sorted(a.root.glob("*/guest/pilot-summary.json"))}
    a.out.write_text(json.dumps(summary,indent=2)+"\n")

