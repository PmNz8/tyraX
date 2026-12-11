"""Frozen high-view histories, candidate aim offsets and independent FP32 ray comparisons."""
import ctypes as C
from functools import lru_cache
import math
import subprocess
from lab15 import *
from build15 import original,selector
import screen13 as screen
import sweep14

def library(mode,sweep=False):
    _,_,files=original(5,1,1,1,"global-historical")
    hdr=files["surface.hpp"].decode().split("struct Node")[0].replace('#include "config.hpp"','')
    wd=WORK/"host"/("aim-"+mode);wd.mkdir(parents=True,exist_ok=True)
    (wd/"surface.hpp").write_text(hdr+"constexpr bool Stats=false;\n}\n",newline="\n")
    (wd/"picker.hpp").write_bytes(selector(files["picker.hpp"],mode))
    src=PARENT/"threshold14.cpp" if sweep else PARENT.parent/"large-maps-13/host13.cpp"
    out=wd/("sweep.dll" if sweep else "select.dll")
    subprocess.run(["g++","-std=c++20","-O2","-ffp-contract=off","-DH7_VARIANT=16179","-DH8_POLICY=4",
        "-DH10_FLAGS=799","-shared","-static-libgcc","-static-libstdc++","-I"+str(wd),str(src),"-o",str(out)],check=True)
    dll=C.CDLL(str(out))
    if sweep:
        dll.sweep.argtypes=[C.c_double]*5+[C.c_void_p]*2;dll.resetSweep.argtypes=[C.c_int]
    else:dll.selectCut.argtypes=[C.c_double]*5+[C.c_int]*3+[C.c_void_p]
    return dll

def tune():
    sim=screen.q.host(base.lab.SRC,base.lab.HOST)
    sim.obs.reference=lru_cache(maxsize=12)(sim.obs.reference)
    modes=("base","lead60","lead80","lead100","lead120")
    libs={mode:library(mode) for mode in modes}
    _,_,rows=read(RESULTS/"A14x/interiorband-pre_10_1_3")
    result=[]
    for r in rows:
        k=r["k"]
        if r["screen"]&1 or (not 164<=k<=204 and (r["h"]<67 or k%12)):continue
        row=dict(k=k,h=r["h"],pitch=r["pitch"],active=r["n"],resident=r["resident"],pressure=r["pressure"],pending=r["busy"])
        settled=lambda cut:np.column_stack((cut[:,0],np.full(len(cut),16,"u4"))).astype("<u4")
        row["targetAtRest"]=screen.assessment(sim,r,settled(r["plan"]))
        row["publishedAtRest"]=screen.assessment(sim,r,settled(r["active"]))
        for mode,dll in libs.items():row[mode]=screen.assessment(sim,r,screen.select(dll,r,r["model"]))
        result.append(row)
    save(RESULTS/"tuning15.json",result)
    for mode in ("targetAtRest","publishedAtRest",*modes):
        vals=[x[mode] for x in result]
        print(mode,len(vals),sum(v["good"]*100<v["hits"]*95 for v in vals),min(v["score"] for v in vals))
if __name__=="__main__":
    if len(sys.argv)==1:tune()
    else:
        mode=sys.argv[1]
        sweep14.library=lambda _:library(mode,True)
        sweep14.main(True)
        (RESULTS/"threshold-final14.json").replace(RESULTS/("threshold15-"+mode+".json"))
