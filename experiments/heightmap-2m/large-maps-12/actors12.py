"""Independently reconstruct the animated actor and terrain contact in the rendered camera."""
from lab12 import *
import numpy as np
from motion12 import project
from support10 import sample,selected
from quality7 import q
from anchors11 import sites
from placement11 import check as placement
from collections import Counter
import math

def inspect(arm,name):
    folder=RESULTS/arm/name
    m,_,rows=read(folder)
    path=Path(os.environ["H9_MEDIA"]);bank=sites(path)[:,:2]
    models=np.fromfile(path/"scene.bin","<f4",90*287*3,offset=64+524288).reshape(90,287,3).astype("f8")
    sim=q.host(lab.SRC,lab.HOST)
    counts=Counter();outside=[];worst=0.;peakRoot=0.;minDepth=math.inf;minFlightClear=math.inf;maxGroundError=0.;visibleSites=set()
    last=oldPose=state=None;blend=0.
    for r in rows:
        k=r["clip"];start=[0,30,55,70][k];size=[30,25,15,20][k]
        if state is not None and state!=k:blend=.18;oldPose=last
        state=k;i=r["sample"];w=r["phase"]
        pose=models[start+i]*(1-w)+models[start+(i+1)%size]*w
        if blend>0:pose=pose+(oldPose-pose)*(blend/.18);blend=max(0.,blend-r["dt"])
        last=pose
        indices=selected(r,bank,16)
        assert len(indices)==r["submitted"]
        if r["screen"]&1 or "active" not in r:continue
        visibleSites.update(int(i) for i in indices)
        q.rebuild(sim,r,None)
        px,pz,h=r["px"],r["pz"],r["h"]
        cs,sn=np.cos(np.radians(r["heading"])),np.sin(np.radians(r["heading"]))
        v=pose@np.array([[-sn,0,cs],[0,1,0],[-cs,0,-sn]])
        centre=sample(sim.draw,px,pz)[0];root=centre+h
        if h<5:
            lift=(h-2)/3
            a,b,c,d=sample(sim.draw,[px-1,px+1,px,px],[pz,pz,pz-1,pz+1])
            normal=np.array([(a-b)*(1-lift)/2,1,(c-d)*(1-lift)/2]);normal/=np.linalg.norm(normal)
            nx,nz=normal[0],normal[2];cross=np.array([[0,nx,0],[-nx,0,-nz],[0,nz,0]])
            v=v@(np.eye(3)+cross+cross@cross/(1+normal[1])).T
        x=px+v[:,0];z=pz+v[:,2];ground=sample(sim.draw,x,z)
        if h<5:root=(ground-v[:,1]).max()*(1-lift)+(centre+5)*lift
        peakRoot=max(peakRoot,abs(root-r["actorY"]))
        u,vv,depth=project(r,x,z,v[:,1]+r["actorY"])
        clearance=float(np.min(v[:,1]+r["actorY"]-ground))
        if h==2:maxGroundError=max(maxGroundError,abs(clearance));counts["onGround"]+=1
        if h>=5:minFlightClear=min(minFlightClear,clearance)
        counts["shown"]+=1;counts["low"]+=int(h<5)
        extent=float(max(np.abs(u).max(),np.abs(vv).max())/224)
        if extent>1 or depth.min()<=0:outside.append([r["i"],r["pitch"],extent])
        worst=max(worst,extent);minDepth=min(minDepth,float(depth.min()))
    doc=dict(frames=dict(counts),outOfFrame=outside,withinPad=sum(-10<=a[1]<=65 for a in outside),
        maxImageFraction=worst,minDepth=minDepth if math.isfinite(minDepth) else None,maxRootMetres=peakRoot,
        minFlyingClearance=minFlightClear if math.isfinite(minFlightClear) else None,
        maxFootError=maxGroundError,sites=sorted(visibleSites))
    save(RESULTS/"camera"/arm/(name+".json"),doc)
    if visibleSites:placement((arm,name))
    else:
        save(RESULTS/"placement"/arm/(name+".json"),dict(frames=len(rows),selectionErrors=[],visible={"n":0},
            exposedPoints=0,footprintSamples=0,reentries=0,source=digest(folder/"H6.bin.gz")))
    print("Camera",arm,name,doc["frames"],"clipped in pad range",doc["withinPad"],flush=True)

if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,*names=job.split(":")
        for name in names:inspect(arm,name)
