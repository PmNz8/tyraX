"""Evaluate settled, supplied cuts on the same cameras with the original ray oracle."""
import ctypes as C
from functools import lru_cache
import gzip
import json
import math
import os
import subprocess
from lab13 import *
from build13 import source
from quality7 import q,observe,pct
from routes import ground

def select_library(strategy):
    folder=WORK/"host"/str(strategy)
    folder.mkdir(parents=True,exist_ok=True)
    _,_,files=source(strategy,1,1)
    # The planner uses only the integer key, footprint bounds and scalar typedefs of Surface.
    header=files["surface.hpp"].decode().split("struct Node")[0]
    header=header.replace('#include "config.hpp"','')
    header+="constexpr bool Stats=false;\n}\n"
    (folder/"surface.hpp").write_text(header,newline="\n")
    (folder/"picker.hpp").write_bytes(files["picker.hpp"])
    out=folder/"picker.dll"
    subprocess.run(["g++","-std=c++20","-O2","-ffp-contract=off","-DH7_VARIANT=16179","-DH8_POLICY=4",
        "-DH10_FLAGS=799","-shared","-static-libgcc","-static-libstdc++","-I"+str(folder),str(D/"host13.cpp"),"-o",str(out)],check=True)
    dll=C.CDLL(str(out))
    dll.selectCut.argtypes=[C.c_double]*5+[C.c_int]*3+[C.c_void_p]
    return dll

def select(dll,r,model):
    plan=np.empty((192,2),"<u4")
    n=dll.selectCut(r["px"],r["pz"],r["h"],r.get("aim",r["yaw"]),r["pitch"],
        model,r.get("bias",3),r.get("direction",1),plan.ctypes.data)
    return plan[:n]

def reconstruct(sim,r,plan,active):
    pose=np.array([r["x"],r["z"],math.radians(r["yaw"]),math.radians(r["pitch"]),r["eye"],r["nx"],r["nz"]],"<f8")
    counts=np.zeros(4,"i4");height=np.zeros(2,"f8");stats=np.zeros(13,"i8")
    addr=lambda a:a.ctypes.data
    sim.lib.rebuild(addr(pose),addr(plan),len(plan),addr(active),len(active),7168,
        *map(addr,[sim.pages,sim.base,sim.tiles,sim.stream,counts,height,stats]))
    sim.draw=sim.tiles[:counts[1]]
    assert counts[0]<=7168 and not stats[3] and not stats[5]
    return counts

@lru_cache(maxsize=256)
def full_pages(x,z):
    return {(0,i,j) for i in range(max(0,x-34),min(256,x+35)) for j in range(max(0,z-34),min(256,z+35))}

def assessment(sim,r,plan):
    counts=reconstruct(sim,r,plan,plan)
    sim.media.cache=full_pages(int(r["x"])//128,int(r["z"])//128)
    all_tiles=sim.full[:sim.lib.uncut(sim.full.ctypes.data)] if counts[2] else None
    data=observe(sim,r,48,all_tiles,True)[0]
    if data["causes"]["source"]:raise ValueError("Incomplete offline residency")
    return dict(plan=len(plan),triangles=int(counts[0]),pressure=int(counts[2]),hits=data["hits"],good=data["geometric"],
        score=pct(data,"geometric"),seam=data["edgeMax"],misses=data["causes"])

def broad(sim,held):
    for i,site in enumerate(sites[:8]):
        if bool(site.get("holdout"))!=held:continue
        ox,oz=site["origin"];ux,uz,vx,vz=site["axes"]
        for margin in spec["offlineMargins"]:
            x=ox+ux*margin;z=oz+uz*margin
            if i>=4:
                x+=vx*(margin+17);z+=vz*(margin+17)
            for offset,h,p in [(0,5,18),(88,5,18),(-90,2,18),(113,40,26),(40,82,57)]:
                yaw=math.degrees(math.atan2(uz,ux))+offset
                boom=9.6*math.cos(math.radians(p))
                cx=np.clip(x-boom*math.cos(math.radians(yaw)),0,32767.999)
                cz=np.clip(z-boom*math.sin(math.radians(yaw)),0,32767.999)
                eye=max(ground(sim.obs.src,x,z)+h+9.6*math.sin(math.radians(p))+.1+.94*np.clip((h-2)/3,0,1),ground(sim.obs.src,cx,cz)+.4)
                yield dict(name=site["name"],margin=margin,offset=offset,px=x,pz=z,x=cx,z=cz,h=h,pitch=p,yaw=yaw,
                    eye=eye,nx=x,nz=z,vx=0,vz=0,model=0 if margin<384 else 9)

def screen(group,strategies):
    sim=q.host(Path(os.environ["H2SRC"]),Path(os.environ["H2HOST"]))
    sim.obs.reference=lru_cache(maxsize=8)(sim.obs.reference)
    dlls={v:select_library(v) for v in strategies}
    if group=="empty":
        from observe13 import summarize
        x,z=8.,12186.
        pose=dict(px=x,pz=z,x=x+9.6*math.cos(math.radians(10)),z=z,eye=ground(sim.obs.src,x,z)+96,
            nx=x,nz=z,h=96.,pitch=-10.,yaw=180.,vx=0.,vz=0.)
        image=assessment(sim,pose,select(dlls[strategies[0]],pose,0))
        counted=summarize([dict(k=0,**image)])
        assert image["hits"]==0 and counted["na"]==1 and not counted["passed"] and not counted["failed"]
        save(RESULTS/"empty13.json",dict(pose=pose,score=image,classification=counted))
        return
    m,_,rows=read(RESULTS/"A12/border-q_10_1_3")
    points=[dict(rows[k],name="border-q",frame=k) for k in (49,95,215,395,485,755,845,999)] if group=="east" else broad(sim,group=="holdout")
    out=[]
    for r in points:
        if group=="steep" and r["h"]<72:continue
        result={key:float(r[key]) if isinstance(r[key],np.floating) else r[key] for key in ("name","frame","margin","offset","px","pz","yaw","pitch","h","eye") if key in r}
        if group=="east":
            # Use the exact A12 plan rather than regenerating its historical directional state.
            result["recorded"]=assessment(sim,r,np.column_stack((r["plan"][:,0],np.full(r["count"],16,"u4"))))
        for st,dll in dlls.items():
            cut=select(dll,r,9 if st==2 else r["model"])
            result[str(st)]=assessment(sim,r,cut)
        out.append(result)
    save(RESULTS/("screen-"+group+"-"+"".join(map(str,strategies))+".json"),out)
    for k in map(str,strategies):
        scored=[r[k] for r in out if r[k]["hits"]]
        print(group,k,len(scored),sum(r["good"]*100>=95*r["hits"] for r in scored),min((r["score"] for r in scored),default=None),max(r[k]["triangles"] for r in out),flush=True)

if __name__=="__main__":
    screen(sys.argv[1],list(map(int,sys.argv[2:])))
