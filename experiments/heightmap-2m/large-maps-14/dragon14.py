"""Reconstruct all posed vertices, including cross-fades and the sloped landing rotation."""
import gzip
import json
from lab14 import *
from motion12 import project
from support10 import sample
from quality7 import q

def inspect(arm,label):
    _,_,rows=read(RESULTS/arm/label)
    models=np.fromfile(Path(os.environ["H9_MEDIA"])/"scene.bin","<f4",90*287*3,offset=64+524288).reshape(90,287,3).astype("f8")
    sim=q.host(base.lab.SRC,base.lab.HOST)
    previous=last=old=None;blend=0.;records=[]
    for r in rows:
        k=r["clip"];start=(0,30,55,70)[k];size=(30,25,15,20)[k]
        if previous is not None and k!=previous:old=last;blend=.18
        previous=k;i=r["sample"];w=r["phase"]
        pose=models[start+i]*(1-w)+models[start+(i+1)%size]*w
        if blend>0:pose=pose+(old-pose)*(blend/.18);blend=max(0.,blend-r["dt"])
        last=pose
        if r["screen"]&1 or "active" not in r:continue
        q.rebuild(sim,r,None)
        angle=np.radians(r["heading"]);sn,cs=np.sin(angle),np.cos(angle)
        px,pz=r["px"],r["pz"]
        dx=-sn*pose[:,0]-cs*pose[:,2];dz=cs*pose[:,0]-sn*pose[:,2];y=pose[:,1]
        if r["h"]<5:
            scale=.5*(1-np.clip((r["h"]-2)/3,0.,1.))
            heights=sample(sim.draw,np.clip([px-1,px+1,px,px],0.,32768.),np.clip([pz,pz,pz-1,pz+1],0.,32768.))
            nx,nz=scale*(heights[0]-heights[1]),scale*(heights[2]-heights[3])
            ny=1/(1+nx*nx+nz*nz)**.5;nx*=ny;nz*=ny
            dot=nx*dx+nz*dz;shift=y-dot/(1+ny);dx=dx+nx*shift;dz=dz+nz*shift;y=ny*y-dot
        x=px+dx;z=pz+dz;y=y+r["actorY"]
        gap=y-sample(sim.draw,np.clip(x,0.,32768.),np.clip(z,0.,32768.))
        u,v,depth=project(r,x,z,y);extent=float(max(np.abs(u).max(),np.abs(v).max())/224)
        group="walking" if r["h"]<=2.001 else "transition" if r["h"]<5 else "flying"
        records.append(dict(k=r["k"],group=group,clip=k,legs=r["legs"],position=[px,pz],heading=r["heading"],yaw=r["yaw"],pitch=r["pitch"],
            h=r["h"],actorY=r["actorY"],eye=r["eye"],minimum=float(gap.min()),vertex=int(gap.argmin()),extent=extent,
            depth=float(depth.min()),grounded=bool(np.min(np.abs(gap))<=.005)))
    out=RESULTS/"dragon14"/arm/(label+".json.gz");out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(gzip.compress(json.dumps(records,separators=(",",":")).encode(),mtime=0))
    summary={}
    for group in ("walking","transition","flying","all"):
        g=[r for r in records if group=="all" or r["group"]==group]
        if not g:continue
        summary[group]=dict(poses=len(g),vertices=287*len(g),below=sum(r["minimum"]<-.003 for r in g),
            belowZero=sum(r["minimum"]<0 for r in g),offscreen=sum(r["extent"]>1 or r["depth"]<=0 for r in g),
            minClearance=min(r["minimum"] for r in g),worstFrame=max(r["extent"] for r in g),grounded=sum(r["grounded"] for r in g))
    save(out.with_suffix("").with_suffix(".json"),summary)
    print(arm,label,summary,flush=True)
if __name__=="__main__":
    for job in sys.argv[1:]:inspect(*job.split(":"))

