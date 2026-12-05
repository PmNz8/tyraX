"""Compute the feasible-plan denominator for every moving or held replay frame."""
import argparse, csv, gzip, hashlib, json, sys, time
from functools import lru_cache
from pathlib import Path
import numpy as np
from deadlines import pose_at

def terrain(stage1):
    raw=(stage1/"reference_native/game/measured/t2m.elf").read_bytes()
    h=np.frombuffer(raw, offset=3472824, count=513**2, dtype="<f4")
    assert hashlib.sha256(h.tobytes()).hexdigest()=="a9be79abf6fcb7caeb2aa654824abc349b80de1e55d2587ba7a6a6a2865a1975"
    return h.reshape(513,513)

def footprint(cam,prev,lead):
    delta=np.clip((cam.eye-prev.eye)[[0,2]]*lead,-32,32)
    xz=cam.eye[[0,2]]
    def tiles(x): return np.clip(((x+512)/32).astype(int),0,31)
    return tuple(np.r_[-512+32*np.maximum(0,tiles(xz+np.minimum(delta,0)-256)-2),
                       -512+32*np.minimum(32,tiles(xz+np.maximum(delta,0)+256)+3)])

def main(a):
    sys.path.insert(0,str(a.regular));from validate import Package
    from cut_oracle import Oracle
    pack=Package((a.pack/"QINDEX.BIN").read_bytes(),(a.pack/"QGEOM.BIN").read_bytes())
    oracle=Oracle(pack)
    # The unmodified oracle independently cross-checks the memoized result.
    baseline=Oracle(pack)
    owner=lru_cache(1024)(oracle.owner)
    masks=lru_cache(4096)(oracle.masks)
    closure=oracle.closure
    @lru_cache(4096)
    def close(cut,node):return closure(set(cut),node,owner(cut))
    oracle.owner=lambda cut:owner(frozenset(cut))
    oracle.masks=lambda cut:masks(frozenset(cut))
    oracle.closure=lambda cut,node,grid:close(frozenset(cut),node)
    h=terrain(a.stage1);cache={};start=time.monotonic()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    partial=a.out.with_suffix(".partial")
    with gzip.open(partial,"wt",newline="") as out:
        wr=csv.writer(out);wr.writerow(["frame","feasible_visible_node:mask"])
        for f in range(1500):
            cam=pose_at(f,h,a.speed);prev=pose_at(max(0,f-1),h,a.speed)
            keep=footprint(cam,prev,a.lead);key=(*cam.eye,*cam.planes[0],*keep)
            if key not in cache:
                _,wanted,_=oracle.plan(cam,keep,a.cap,a.rep)
                cache[key]=wanted
                if f%240==0:
                    assert wanted==baseline.plan(cam,keep,a.cap,a.rep)[1],f
            wr.writerow([f," ".join(f"{i}:{mask}" for i,mask in sorted(cache[key].items()))])
    partial.replace(a.out)
    print(a.out,"poses",len(cache),"elapsed seconds",round(time.monotonic()-start,1),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("regular","pack","stage1","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--rep",choices=("list","strip"),required=True);p.add_argument("--cap",type=int,default=15000)
    p.add_argument("--lead",type=float,default=60);p.add_argument("--speed",type=int,choices=(20,40),required=True)
    main(p.parse_args())

