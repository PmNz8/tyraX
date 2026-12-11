"""Exercise both endpoints of the pitch ramp with a persistent target and FP32 master rays."""
import hashlib
import math
from lab15 import *
from screen15 import library
from screen13 import assessment
from quality7 import q
from routes import ground

def run():
    lib=library(FINAL_SELECTOR,True);sim=q.host(base.lab.SRC,base.lab.HOST)
    results=[]
    for site,x,z in (("interior",17632.,14172.),("side",1024.,18727.),("corner",1024.,1033.)):
        for h in (72.,80.,86.):
            for direction in (1,-1):
                lib.resetSweep(9)
                values=[55.,56.99,57.,57.01,59.,60.99,61.,61.01,63.]
                for pitch in values[::direction]:
                    yaw=26.5;plan=np.empty((192,2),"<u4");state=np.empty(8,"i4")
                    n=lib.sweep(x,z,h,yaw,pitch,plan.ctypes.data,state.ctypes.data)
                    rad=math.radians(pitch);boom=9.6*math.cos(rad)
                    cx=x-boom*math.cos(math.radians(yaw));cz=z-boom*math.sin(math.radians(yaw))
                    eye=max(ground(sim.obs.src,x,z)+h+9.6*math.sin(rad)+1.04,ground(sim.obs.src,cx,cz)+.4)
                    pose=dict(x=cx,z=cz,h=h,eye=eye,px=x,pz=z,nx=x,nz=z,yaw=yaw,pitch=pitch,vx=0,vz=0)
                    cut=plan[:n]
                    results.append(dict(site=site,direction=direction,pose=pose,n=n,state=state.tolist(),planHash=hashlib.sha256(cut).hexdigest(),
                                        **assessment(sim,pose,cut)))
    save(RESULTS/"pitch-sweep15.json",results)
    print("Pitch sweep",len(results),sum(r["good"]*100>=95*r["hits"] for r in results))
if __name__=="__main__":run()
