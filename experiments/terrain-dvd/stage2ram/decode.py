"""Decode sparse cache, VIF and allocator readback; retain all observed frame identities."""
import argparse
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import struct

EXTRA="freeEE freeGS stage cycle lap surface records packages live retired inputBytes ready queue held".split()
def decode(kit,guest):
    spec=importlib.util.spec_from_file_location("q4_cache_fields",kit/"ram/repro/analyze_cache.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    fields=list(mod.FIELDS)
    split=fields.index("crossingSlots")
    fields[split:split]=EXTRA
    blob=(guest/"payload.bin").read_bytes()
    hdr=dict(zip(mod.HEADER,struct.unpack_from("<8I",blob)))
    if hdr["rowBytes"]!=len(fields)*4:
        from arena_fields import FIELDS
        fields[split+len(EXTRA):split+len(EXTRA)]=FIELDS
    assert hdr["magic"]==0x33434351 and hdr["capacity"]==hdr["rows"] and hdr["loggerBytes"]==len(blob) and hdr["dropped"]==0
    assert len(fields)*4==hdr["rowBytes"]
    rows=[dict(zip(fields,vals)) for vals in struct.iter_unpack("<"+"I"*len(fields),blob[32:])]
    assert all(r["frame"]<s["frame"] for r,s in zip(rows,rows[1:]))
    for r in rows:
        r["measuredCacheHeap"]=sum(r[k] for k in mod.HEAP)
        assert r["parserErrors"]==0 and r["kicks"]==r["mscal"]+r["mscnt"] and r["terrainBBoxCalls"]==r["terrainBBoxHits"]+r["terrainBBoxMisses"]
    with gzip.open(guest/"cache-frames.csv.gz","wt",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    turn={str(r["frame"]):r for r in rows if r["frame"] in {0,1,1188,1980,rows[-1]["frame"]}}
    meta=dict(header=hdr,lastFrame=rows[-1]["frame"],turns=turn,minFreeEE=min(r["freeEE"] for r in rows),minFreeGS=min(r["freeGS"] for r in rows),maxHeapUsed=max(r["heapUsed"] for r in rows),maxIdentifiedCache=max(r["measuredCacheHeap"] for r in rows))
    (guest/"cache-summary.json").write_text(json.dumps(meta,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("kit",type=Path);p.add_argument("guest",type=Path)
    a=p.parse_args();decode(a.kit,a.guest)
