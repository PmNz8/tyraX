"""Bind whole-grid incidence to the actual post-budget guest cuts.

The inherited diagnostic for failed rays asks for an uncapped reconstruction.
It can replace resolve.dll's current grid. Never measure its state after scoring.
"""
import hashlib
import numpy as np
from lab16 import RESULTS, read, read_json, save_json, sha
import observe13
from quality7 import q


def mesh(sim):
    n=sim.lib.proof(sim.unbounded.ctypes.data)
    assert 0<n<=len(sim.unbounded)
    stream=sim.unbounded[:n]
    stats=q.incidence(stream)
    assert 2*stats["pairs"]+stats["boundary"]==3*n
    # The other five fields include scratch values and are not positions.
    return stats,hashlib.sha256(stream[:,:,:3].tobytes()).hexdigest()


def bind(sim,arm,label):
    folder=RESULTS/arm/label
    report=RESULTS/"quality13"/arm/(label+".json")
    doc=read_json(report)
    m,_,rows=read(folder)
    assert doc["source"]==sha(folder/"H6.bin.gz") and m["detail"]
    xyz=np.frombuffer(observe13.lab10.blob(folder,"xyz"),"<f4").reshape(-1,3,4)
    deep=[item for item in doc["deep"] if "topology" in item]
    witnesses=[r for r in rows if r["witness"]]
    assert deep and [p["k"] for p in deep]==[r["k"] for r in witnesses]
    steps=[];changed=[];v=0
    for r,item in zip(witnesses,deep):
        actual=xyz[v:v+r["tri"]]
        v+=r["tri"]
        # Rebuild checks active and planned cuts, guest triangle count, XYZ,
        # contact, pressure, surviving tiles and the guest CRC when present.
        delta=q.rebuild(sim,r,actual)
        selected,digest=mesh(sim)
        step=dict(k=r["k"],cap=r["cap"],pressure=r["pressure"],submitted=r["tri"],
                  gridXYZ=digest,maxGuestY=delta["maxY"],**selected)
        if r["pressure"]:
            # Force the path a cache hit can skip, then restore and check again.
            sim.lib.uncut(sim.full.ctypes.data)
            alternate,other=mesh(sim)
            step.update(uncappedTriangles=alternate["triangles"],uncappedXYZ=other)
            assert q.rebuild(sim,r,actual)==delta
            assert mesh(sim)==(selected,digest)
            if item["topology"]!=selected:
                assert item["topology"]==alternate,(arm,label,r["k"])
                changed.append(r["k"])
                item["topology"]=selected
        assert item["topology"]==selected,(arm,label,r["k"])
        steps.append(step)
    assert v==len(xyz)==doc["witnessTriangles"]
    if changed:
        print("Rebound",arm,label,changed,flush=True)
        observe13.save(report,doc)
    return dict(trace=doc["source"],xyz=sha(folder/"H6.xyz.gz"),quality=sha(report),
                guestTriangles=v,steps=steps)


def verify(jobs,partial=False):
    ready=[(a,l) for g,a,l in jobs if (RESULTS/"quality13"/a/(l+".json")).is_file()]
    if partial and not ready:return
    assert ready and (partial or len(ready)==len(jobs))
    sim=q.host(observe13.lab.SRC,observe13.lab.HOST)
    receipts={a+"/"+l:bind(sim,a,l) for a,l in ready}
    if len(ready)==len(jobs):save_json(RESULTS/"boundTopology16.json",receipts)
    steps=[s for run in receipts.values() for s in run["steps"]]
    print("Selected cuts",len(steps),"pressure",sum(bool(s["pressure"]) for s in steps),
          "edge pairs",sum(s["pairs"] for s in steps),flush=True)


if __name__=="__main__":
    from rollup16 import plan
    verify(plan(("proof",)))
