"""Exercise integer truncation, yaw and pitch hysteresis with the real persistent selector."""
import ctypes as C
import hashlib
import math
import subprocess
from lab14 import *
import screen13 as screen
from routes import ground

def library(final=False):
    screen.select_library(11)
    wd=WORK/"host/11"
    if final:
        import footprint14
        fresh=WORK/"host/threshold-final"
        fresh.mkdir(parents=True,exist_ok=True)
        (fresh/"picker.hpp").write_bytes(footprint14.apply((wd/"picker.hpp").read_bytes(),"global"))
        (fresh/"surface.hpp").write_bytes((wd/"surface.hpp").read_bytes())
        wd=fresh
    out=wd/"sweep.dll"
    subprocess.run(["g++","-std=c++20","-O2","-ffp-contract=off","-DH7_VARIANT=16179","-DH8_POLICY=4",
        "-DH10_FLAGS=799","-shared","-static-libgcc","-static-libstdc++","-I"+str(wd),str(D/"threshold14.cpp"),"-o",str(out)],check=True)
    lib=C.CDLL(str(out))
    lib.sweep.argtypes=[C.c_double]*5+[C.c_void_p]*2
    lib.resetSweep.argtypes=[C.c_int]
    return lib

def main(final=False):
    lib=library(final);sim=screen.q.host(base.lab.SRC,base.lab.HOST)
    result=[]
    near=lambda vals:[b+d for b in vals for d in (-.01,0.,.01)]
    for site in (("side","corner","interior") if final else ("side","corner")):
        for axis,values in (("height",near([64,72,80])),("edge",near([1024,1025])),
                            ("pitch",near([44,45,46,54,55,56])),("yaw",near([20.5,22.5,24.5]))):
            for direction in (1,-1):
                lib.resetSweep(9)
                history=None
                # Warm the real hysteresis from the relevant side of the transition.
                seq=sorted(values,reverse=direction<0)
                guard=seq[0]-direction*(12 if axis in ("pitch","yaw") else 2)
                for index,value in enumerate([guard]+seq):
                    margin=value if axis=="edge" else 1024.
                    x,z=(20137.+margin-1024,15259.) if site=="interior" else (margin,18727. if site=="side" else margin+9)
                    yaw=(0. if site=="side" else 42.)+(value if axis=="yaw" else 0.)
                    h=value if axis=="height" else 73.
                    pitch=value if axis=="pitch" else 50.
                    plan=np.empty((192,2),"<u4");state=np.empty(8,"i4")
                    n=lib.sweep(x,z,h,yaw,pitch,plan.ctypes.data,state.ctypes.data)
                    if index==0:continue
                    boom=9.6*math.cos(math.radians(pitch));cx=x-boom*math.cos(math.radians(yaw));cz=z-boom*math.sin(math.radians(yaw))
                    eye=max(ground(sim.obs.src,x,z)+h+9.6*math.sin(math.radians(pitch))+1.04,ground(sim.obs.src,cx,cz)+.4)
                    pose=dict(x=cx,z=cz,eye=eye,px=x,pz=z,nx=x,nz=z,h=h,yaw=yaw,pitch=pitch,vx=0,vz=0)
                    cut=plan[:n];keys=set(map(int,cut[:,0]))
                    result.append(dict(site=site,axis=axis,direction=direction,value=value,pose=pose,selectorState=state.tolist(),
                        planHash=hashlib.sha256(cut).hexdigest(),changed=0 if history is None else len(keys^history),
                        **screen.assessment(sim,pose,cut)))
                    history=keys
    save(RESULTS/("threshold-final14.json" if final else "threshold-offline14.json"),result)
    print("Offline threshold poses",len(result),"G95",sum(r["good"]*100>=95*r["hits"] for r in result),flush=True)

if __name__=="__main__":main("final" in sys.argv)
