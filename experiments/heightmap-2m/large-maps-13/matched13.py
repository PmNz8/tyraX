"""Evaluate the eight captured A12 viewpoints on each candidate publication and its actual DVD slots."""
from lab13 import *
from quality7 import q
from observe13 import score
from screen13 import reconstruct

def fixed(arm,label):
    control=read(RESULTS/"A12/border-q_10_1_3")[-1]
    measured=read(RESULTS/arm/label)[-1]
    sim=q.host(lab.SRC,lab.HOST)
    always=("px","pz","yaw","pitch","h")
    a=next(r["k"] for r in control if not r["screen"]&1)
    b=next(r["k"] for r in measured if not r["screen"]&1)
    frames=(49,95,215,395,485,755,845,999)
    slots={};out=[]
    for r in measured:
        if r["done"]!=NONE:slots[r["slot"]]=q.triple(r["done"])
        for k in frames:
            if min(len(measured)-1,b+k-a)!=r["k"]:continue
            base=control[k]
            assert all(abs(r[v]-base[v])<.0001 for v in always),(k,r["k"])
            forced=dict(r,**{v:base[v] for v in "x z eye h yaw pitch vx vz nx nz".split()})
            counts=reconstruct(sim,forced,r["plan"],r["active"])
            sim.media.cache=set(slots.values());forced["pressure"]=counts[2]
            o=score(sim,forced,48,True)
            out.append(dict(A12frame=k,B13frame=r["k"],eye=base["eye"],x=base["x"],z=base["z"],
                plan=r["count"],nodes=r["n"],slots=r["resident"],triangles=int(counts[0]),**o))
    assert len(out)==len(frames)
    save(RESULTS/"matched13"/arm/(label+".json"),out)
if __name__=="__main__":
    fixed(*sys.argv[1:3])

