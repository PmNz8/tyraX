"""Compare actual animated flying-envelope and framing exceptions on both northwest passes."""
from lab13 import *
from motion12 import project
from support10 import sample
from quality7 import q

def inspect(arm,label):
    _,_,rows=read(RESULTS/arm/label)
    models=np.fromfile(Path(os.environ["H9_MEDIA"])/"scene.bin","<f4",90*287*3,offset=64+524288).reshape(90,287,3).astype("f8")
    sim=q.host(lab.SRC,lab.HOST)
    last=old=state=None;blend=0.;peak=None;inside=[];outside=[];count=0
    for r in rows:
        k=r["clip"];start=(0,30,55,70)[k];size=(30,25,15,20)[k]
        if state is not None and k!=state:old=last;blend=.18
        state=k;i=r["sample"];w=r["phase"]
        pose=models[start+i]*(1-w)+models[start+(i+1)%size]*w
        if blend>0:
            pose=pose+(old-pose)*(blend/.18)
            blend=max(0.,blend-r["dt"])
        last=pose
        if r["h"]<5 or r["screen"]&1:continue
        count+=1
        q.rebuild(sim,r,None)
        angle=np.radians(r["heading"]);sn,cs=np.sin(angle),np.cos(angle)
        x=r["px"]-sn*pose[:,0]-cs*pose[:,2];z=r["pz"]+cs*pose[:,0]-sn*pose[:,2]
        y=pose[:,1]+r["actorY"]
        gap=y-sample(sim.draw,x,z)
        vertex=int(np.argmin(gap));minimum=float(gap[vertex])
        u,v,depth=project(r,x,z,y)
        extent=float(max(np.abs(u).max(),np.abs(v).max())/224)
        if minimum<0 or extent>1 or depth.min()<=0 or peak is None or minimum<peak["clearance"]:
            detail=dict(k=r["k"],phase=r["legs"],position=[r["px"],r["pz"]],yaw=r["yaw"],height=r["h"],pitch=r["pitch"],
                eye=r["eye"],root=r["actorY"],clearance=minimum,vertex=vertex,vertexXZ=[float(x[vertex]),float(z[vertex])],extent=extent)
            if peak is None or minimum<peak["clearance"]:peak=detail
            if minimum<0:inside.append(detail)
            if extent>1 or depth.min()<=0:outside.append(detail)
    return dict(observed=count,worst=peak,below=inside,offscreen=outside)

def main():
    report={}
    for arm in ("A12r","B13"):
        for rep in (1,2):
            name=f"nw-40-q{rep}_10_1_3"
            result=inspect(arm,name);report[arm+"/"+name]=result
            print(arm,rep,"ground",len(result["below"]),result["worst"]["clearance"],"frame",len(result["offscreen"]),flush=True)
    save(RESULTS/"dragon13.json",report)
if __name__=="__main__":main()
