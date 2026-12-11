"""Locate the held-out border failure in visible world rays, with the original denominator."""
from lab12 import *
from metrics7 import loadz
from detail8 import ok
from collections import Counter

def explain(arm):
    name="border-q_10_1_3";m,t,rows=read(RESULTS/arm/name)
    rays=loadz(RESULTS/"quality"/arm/(name+".json.gz"))
    assert [r["i"] for r in rows]==[x["i"] for x in rays]
    groups={};examples=[]
    for r,o in zip(rows,rays):
        image=o["obs"][0];shown=not r["screen"]&1;success=ok(image,"geometric")
        causes=dict(image["causes"])
        causes["phase"]-=image["early"]
        misses=image["hits"]-image["geometric"]
        assert sum(causes.values())==misses and min(causes.values())>=0
        key=("visible" if shown else "panel")+("Pass" if success else "Miss")
        g=groups.setdefault(key,Counter());g["frames"]+=1;g["reference"]+=image["hits"]
        g["geometricMiss"]+=misses;g.update(causes)
        if r["k"] in (49,95,215,395,485,755,845,999):
            examples.append(dict(k=r["k"],panel=not shown,px=r["px"],pz=r["pz"],heading=r["heading"],yaw=r["yaw"],
                pitch=r["pitch"],h=r["h"],moved=r["moved"],reason=r["reason"],slots=r["resident"],nodes=r["n"],plan=r["count"],
                triangles=r["tri"],queued=r["queued"],radial=4096,hits=image["hits"],meetsGeometry=image["geometric"],
                pixelMisses=causes,phaseOnly=image["early"],minors=[image["missing"],image["extra"]]))
    return dict(groups={k:dict(v) for k,v in groups.items()},examples=examples)
if __name__=="__main__":
    save(RESULTS/"border.json",{a:explain(a) for a in ("sourceA","B")})
