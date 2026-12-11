"""Time geometry and input against main entry or the external relocation, including hidden work."""
from lab12 import *
from metrics7 import loadz
from detail8 import ok
from entry11 import window,check_latch
import math

def evaluate(arm,name):
    folder=RESULTS/arm/name
    m,_,rows=read(folder)
    observed=loadz(RESULTS/"quality"/arm/(name+".json.gz"))
    assert len(rows)==len(observed)
    clocks=[];clock=rows[0]["firstFlip"]/MS;pending=True
    for r,o in zip(rows,observed):
        assert r["i"]==o["i"]
        r["geom"]=ok(o["obs"][0],"geometric");r["phaseOK"]=ok(o["obs"][0],"credit")
        if r["k"]:clock+=r["interval"]/MS
        clocks.append(clock)
        if r["jump"]:pending=True
        assert bool(r["screen"]&4)==pending
        if pending:
            r["local"]=check_latch(r)
            assert not r["moved"]
            pending=bool(r["screen"]&1)
        if r["late"]:assert r["done"]==NONE
    cuts=sorted(set([0]+[r["k"] for r in rows if r["jump"]]+[len(rows)]))
    windows=[]
    for a,b in zip(cuts,cuts[1:]):
        seg=rows[a:b];w=window(seg,clocks,a==0,16);origin=w["requestMs"]
        def snap(r):
            return dict(k=r["k"],i=r["i"],ms=clocks[r["k"]]-origin,panel=bool(r["screen"]&1),
                        geom=r["geom"],phase=r["phaseOK"],sites=r["submitted"])
        before=[r for r in seg if clocks[r["k"]]-origin<500.5]
        after=[r for r in seg if clocks[r["k"]]-origin>=500.5]
        w["externalDeadline"]={"prior":snap(before[-1]) if before else None,
            "atOrAfter":snap(after[0]) if after else None,
            "step30":snap(seg[30]) if len(seg)>30 else None}
        first=next((r for r in seg if r["done"]!=NONE),None)
        w["firstInstalled"]=snap(first) if first else None
        if first:
            frameStart=clocks[first["k"]]-first["whole"]/MS-origin
            ioStart=frameStart+(first["control"]+first["choose"])/MS
            w["firstInstalled"]["ioBoundsMs"]=[ioStart,ioStart+first["io"]/MS]
        moved=[r for r in seg if r["moved"]]
        w["maxCommandDistance"]=max((r["moved"] for r in moved),default=0)
        w["maxAppliedOverCurrentCommand"]=max((r["moved"]-r["asked"] for r in moved),default=0)
        assert w["maxAppliedOverCurrentCommand"]<=1e-8
        windows.append(w)
    save(RESULTS/"entry"/arm/(name+".json"),dict(windows=windows,source=digest(folder/"H6.bin.gz")))
    print(arm,name,[(w["hidden"],w["shown"]["geometric"],w["shown"]["n"]) for w in windows],flush=True)

if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,*labels=job.split(":")
        for label in labels:evaluate(arm,label)
