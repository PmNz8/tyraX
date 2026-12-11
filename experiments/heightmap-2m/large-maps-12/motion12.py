"""Measure surface corrections at identical world coordinates on successive cuts."""
from lab12 import *
import numpy as np
from quality7 import q
from support10 import sample
from math import sin,cos,tan,pi,radians

def project(r,x,z,y):
    yaw,pitch=map(radians,(r["yaw"],r["pitch"]))
    dx,dz,dy=x-r["x"],z-r["z"],y-r["eye"]
    forward=dx*cos(yaw)+dz*sin(yaw)
    depth=forward*cos(pitch)-dy*sin(pitch)
    scale=224/tan(pi/6)/np.maximum(.001,depth)
    return (dz*cos(yaw)-dx*sin(yaw))*scale,(forward*sin(pitch)+dy*cos(pitch))*scale,depth

def test(arm,label):
    m,_,rows=read(RESULTS/arm/label)
    sim=q.host(lab.SRC,lab.HOST)
    records={};prior=None;slots={}
    for r in rows:
        if r["done"]!=NONE:slots[r["slot"]]=q.triple(r["done"])
        sim.media.cache=set(slots.values())
        q.rebuild(sim,r,None)
        current=sim.draw
        if prior is not None and r["i"]>=0 and not (r["screen"]&1 or prev["screen"]&1 or r["jump"]):
            pose=tuple(r[k] for k in "x z eye h yaw pitch vx vz".split())+("",)
            _,_,img=sim.obs.assess(current,pose,4096,sim.domain,sim.media.cache,48)
            # One in sixteen of the independent image rays, fixed lattice.
            hit=(img["hit"]&img["shown"]&(img["reference"]<=800)).reshape(48,48)[1::4,1::4]
            mask=hit.ravel()
            phase=img["step"].reshape(48,48)[1::4,1::4].ravel()[mask]<0
            xz=sim.obs.last[0].reshape(48,48,-1)[1::4,1::4,4:6].reshape(-1,2)[mask]
            if len(xz):
                x,z=xz.T
                # A cut and the positional samples live inside the half-open world.
                valid=(x>=0)&(z>=0)&(x<32768)&(z<32768)
                x,z,phase=x[valid],z[valid],phase[valid]
                if len(x):
                    before=sample(prior,x,z);after=sample(current,x,z)
                    u0,v0,_=project(r,x,z,before);u1,v1,d=project(r,x,z,after)
                    for category,keep in (("transition",phase),("settled",~phase)):
                        ids=np.flatnonzero(keep&(d>.1)&(abs(u1)<=225)&(abs(v1)<=225))
                        if not ids.size:continue
                        height=abs(after[ids]-before[ids]);pixels=np.hypot(u1[ids]-u0[ids],v1[ids]-v0[ids])
                        state=records.setdefault(category,dict(n=0,steps=0,over10cm=0,over25cm=0,overPixel=0,
                            changing=0,maxMetres=0.,maxPixels=0.,worst=None))
                        state["n"]+=len(ids);state["steps"]+=1
                        state["changing"]+=int((height>.0001).sum())
                        state["over10cm"]+=int((height>.1).sum());state["over25cm"]+=int((height>.25).sum())
                        state["overPixel"]+=int((pixels>1).sum())
                        state["maxMetres"]=max(state["maxMetres"],float(height.max()))
                        if pixels.max()>state["maxPixels"]:
                            j=ids[int(pixels.argmax())]
                            state["maxPixels"]=float(pixels.max())
                            state["worst"]=[r["i"],float(x[j]),float(z[j]),float(before[j]),float(after[j])]
        prior=current.copy();prev=r
    save(RESULTS/"motion"/arm/(label+".json"),dict(rays=48,lattice="1::4",metres=800,groups=records))
    print("Fixed XZ",arm,label,records,flush=True)

if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,*labels=job.split(":")
        for label in labels:test(arm,label)
