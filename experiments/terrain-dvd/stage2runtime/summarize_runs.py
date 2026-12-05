"""Summarize warm timings and emitted surface/stream cost from Stage 2 guest rows."""
import argparse,csv,gzip,json
import itertools
from pathlib import Path
import numpy as np
def dist(v):
    return dict(zip(["p50","p95","p99","p999","max"],map(float,np.percentile(v,[50,95,99,99.9,100]))))|{"mean":float(np.mean(v))}
def run(root):
    with gzip.open(root/'guest/frames.csv.gz','rt') as f:
        cols=f.readline().strip().split(",")
        x=np.loadtxt(f,delimiter=',',dtype=np.int64)
    allrows=x.view([(k,np.int64) for k in cols]).reshape(-1);r=allrows[1:]
    result={"frames":len(allrows),"cfg":(root/"QTEST.CFG").read_text().strip(),
            "hashes":{k:v for k,v in json.loads((root/"guest/run.json").read_text()).items() if k in ["embedded_elf","image_sha256"]}}
    for k in ("clock_loop","clock_period","clock_end","q_select","q_prepare","q_submit","q_decode","q_maxAtom"):
        result[k]=dist(r[k]/294912)
    for k in ("q_records","clock_stride1","clock_stride2","q_bags","q_queue","q_liveBytes","q_fallback","q_retiredBytes"):
        result[k]=dist(r[k])
    for k in ("q_realReads","q_readBytes","q_usedBytes","q_blockedRam","q_cancels","q_splits","q_merges","q_overTime","q_denied"):
        result[k]=int(np.sum(allrows[k]))
    ms=r["clock_loop"]/294912
    result["over10"]=int(np.sum(ms>10))
    result["over16_67"]=int(np.sum(ms>16.67))
    target=int(result["cfg"].split()[1])
    over=r["clock_stride1"]>target
    result["triangleBudget"]={"nominal":target,"framesOver":int(np.count_nonzero(over)),
        "longestRun":max((sum(1 for _ in group) for high,group in itertools.groupby(over) if high),default=0),
        "maximum":int(r["clock_stride1"].max())}
    result["turns"]={str(i):dict(loop=float(allrows["clock_loop"][i])/294912,
        triangles=int(allrows["clock_stride1"][i]),records=int(allrows["q_records"][i]),
        packages=int(allrows["clock_stride2"][i]),bags=int(allrows["q_bags"][i])) for i in [1188,1980] if i<len(allrows)}
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("runs",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    res={d.name:run(d) for d in sorted(a.runs.iterdir()) if (d/"guest/frames.csv.gz").exists()}
    a.output.write_text(json.dumps(res,indent=2)+"\n")

