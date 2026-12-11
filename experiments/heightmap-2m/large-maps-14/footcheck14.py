"""Screen the two generic high-view allocations at the recorded transition and separate interior cameras."""
import ctypes as C
import math
import subprocess
from lab14 import *
import screen13 as screen
import footprint14
from routes import ground

def library(mode):
    basefolder=WORK/"host/11"
    folder=WORK/"host"/("foot-"+mode)
    folder.mkdir(exist_ok=True,parents=True)
    (folder/"surface.hpp").write_bytes((basefolder/"surface.hpp").read_bytes())
    picker=(basefolder/"picker.hpp").read_bytes()
    (folder/"picker.hpp").write_bytes(footprint14.apply(picker,mode))
    path=folder/"picker.dll"
    subprocess.run(["g++","-std=c++20","-O2","-ffp-contract=off","-DH7_VARIANT=16179","-DH8_POLICY=4","-DH10_FLAGS=799",
        "-shared","-static-libgcc","-static-libstdc++","-I"+str(folder),str(PREV/"host13.cpp"),"-o",str(path)],check=True)
    lib=C.CDLL(str(path));lib.selectCut.argtypes=[C.c_double]*5+[C.c_int]*3+[C.c_void_p]
    return lib
def screen_all():
    sim=screen.q.host(base.lab.SRC,base.lab.HOST)
    libs={"original":screen.select_library(11),**{mode:library(mode) for mode in ("overlap","global")}}
    data=[]
    for name in ("sideband","cornerband"):
        _,_,rs=read(RESULTS/"B14x"/(name+"-q1_10_1_3"))
        for r in rs:
            if r["screen"]&1 or r["h"]<72 or (r["k"]%7 and not 190<=r["k"]<=238):continue
            data.append((name,r))
    for ox,oz,yaw in ((1120.,19800.,0.),(31611.,1160.,135.),(1175.,31000.,-25.),(15300.,17150.,40.),(1450.,1420.,15.)):
        for distance in (0.,75.,150.):
            for h,pitch in ((72.,47.),(80.,59.),(90.,65.)):
                x,z=ox+distance,oz;y=math.radians(yaw);p=math.radians(pitch)
                cx=x-9.6*math.cos(p)*math.cos(y);cz=z-9.6*math.cos(p)*math.sin(y)
                eye=max(ground(sim.obs.src,x,z)+h+9.6*math.sin(p)+1.04,ground(sim.obs.src,cx,cz)+.4)
                data.append(("independent",dict(k=len(data),x=cx,z=cz,h=h,eye=eye,px=x,pz=z,nx=x,nz=z,yaw=yaw,pitch=pitch,vx=0,vz=0,model=9)))
    out=[]
    for name,r in data:
        rec=dict(site=name,k=r["k"],pose={v:r[v] for v in ("px","pz","yaw","pitch","eye","h")})
        for mode,dll in libs.items():
            cut=screen.select(dll,r,r["model"]);rec[mode]=screen.assessment(sim,r,cut)
        out.append(rec)
    save(RESULTS/"footprint-screen14.json",out)
    for site in ("sideband","cornerband","independent"):
        g=[r for r in out if r["site"]==site]
        print(site,len(g),{m:(sum(r[m]["good"]*100>=95*r[m]["hits"] for r in g),min(r[m]["score"] for r in g)) for m in libs},flush=True)
if __name__=="__main__":screen_all()

