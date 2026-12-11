"""Compile generated programs from the byte-identified stage 12 translation unit."""
import hashlib
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile
from lab13 import BASE,D,WORK,load,save,lab,sites,spec
from build8 import layout,native
from build10 import OLD
import os

def change(body, old, new):
    assert body.count(old)==1, old
    return body.replace(old,new)

def source(strategy,logger,render):
    baseline=load(BASE/"results/B/build.json")
    with ZipFile(BASE/"results/source.zip") as z:
        files={k:z.read(h+"/"+k) for k,h in baseline["source"].items()}
    assert all(hashlib.sha256(v).hexdigest()==baseline["source"][k] for k,v in files.items())
    pre=baseline["preamble"].replace("H7_LOG 1",f"H7_LOG {logger}").replace("H9_RENDER 1",f"H9_RENDER {render}")
    files["config.hpp"]=change(files["config.hpp"],baseline["preamble"].encode(),pre.encode())
    if strategy:
        picker=files["picker.hpp"].decode()
        a=picker.index("        I margin=")
        b=picker.index("        alt=h;",a)
        files["picker.hpp"]=(picker[:a]+"        // The submitted cover is bounded by Budget using its actual projected cost.\n        cap=f.units;\n"+picker[b:]).encode()
    if strategy==2:
        pilot=files["pilot.hpp"].decode()
        files["pilot.hpp"]=change(pilot,"std::min({x,z,32768-x,32768-z})<384||(climb&&pitch<40)","(climb&&pitch<40)").encode()
    if strategy>=3:
        picker=files["picker.hpp"].decode()
        picker=change(picker,"I model=0,tilt=-1","I offsetX=0,offsetZ=0;\n    I model=0,tilt=-1")
        picker=change(picker,"        I dot=X[dir]*dx", "        dx-=offsetX;dz-=offsetZ;\n        I dot=X[dir]*dx")
        start="        for(I i=std::max(f.u/1024,"
        picker=change(picker,start,"""        offsetX=offsetZ=0;
        if(h>=72&&tilt>=5&&std::min({x-f.u,z-f.v,f.u+f.n-1-x,f.v+f.n-1-z})<=1024){
            // Project the centre ray onto the local horizontal plane. Protect
            // the overhead budget with the same exact emitted triangle cap.
            constexpr double rad=.017453292519943295;
            double reach=std::min(96.,h/std::tan(std::max(45.,pitch)*rad));
            offsetX=I(std::round(reach*std::cos(yaw*rad)));
            offsetZ=I(std::round(reach*std::sin(yaw*rad)));
            cap=f.units;
        }
"""+start)
        scale={3:1.,4:.4,5:.65,6:.80,7:.2}.get(strategy,.4)
        picker=change(picker,"std::min(96.,h/std::tan(std::max(45.,pitch)*rad))",
            f"{scale}*std::min(96.,h/std::tan(std::max(45.,pitch)*rad))")
        if strategy in (8,9,10,11):
            floor={8:80,9:112,10:136,11:80}[strategy]
            picker=change(picker,"        alt=h;",f"""        if(h<64){{
            // Count the part of a 512 m local neighbourhood inside the finite world.
            // Keep a minimum for inward views. Interior plans retain all available slots.
            I spanX=256+std::min({{256,x-f.u,f.u+f.n-1-x}});
            I spanZ=256+std::min({{256,z-f.v,f.v+f.n-1-z}});
            cap=std::min(cap,{floor}+(f.units-{floor})*spanX*spanZ/(512*512));
        }}
        alt=h;""")
        files["picker.hpp"]=picker.encode()
    if strategy>=4:
        # A previous overflow is a hint only. The index is rebuilt for the current cut.
        budget=files["budget.hpp"].decode()
        budget=change(budget,"if(protect&&s.cam.cap<7168){indexed();return;}",
            """static bool overflowLast=false;
        if(protect&&(s.cam.cap<7168||overflowLast)){
            indexed();
            overflowLast=s.cam.cap==7168&&s.extras[7]!=0;
            return;
        }""")
        budget=change(budget,"        if(!m.overflow)return;","        if(!m.overflow)return;\n        overflowLast=s.cam.cap==7168;")
        if strategy==11:
            budget=change(budget,"        overflowLast=s.cam.cap==7168;",
                """        overflowLast=s.cam.cap==7168;
        if(protect&&overflowLast){
            // The first saturated full cover has already been packed once.
            // Compute costs for this publication and emit its fitting prefix once.
            indexed();
            return;
        }""")
        files["budget.hpp"]=budget.encode()
    game=files["game.cpp"].decode()
    game=change(game,'#include "pilot.hpp"','#include "pilot.hpp"\n#include "edge13.hpp"')
    game=change(game,"void photograph(U k)",'#include "cutlog13.hpp"\nvoid photograph(U k)')
    game=change(game,"route>28","route>49||route==29")
    game=change(game,"    if(route>=24&&route<=26){","    EdgeTour tour;\n    if(route>=30)tour.start(a,(route-30)/2,(route&1)!=0);\n    if(route>=24&&route<=26){")
    game=change(game,"        if(route==28){","        if(route>=30)tour.update(a,(route-30)/2,(route&1)!=0,arrival.pending,dt);\n        else if(route==28){")
    game=change(game,"            write(logFile,p.active,p.n*sizeof(Mark));write(logFile,p.plan,p.count*sizeof(Mark));",
        "            if(route>=30)writeEdgeCuts(p);\n            else{write(logFile,p.active,p.n*sizeof(Mark));write(logFile,p.plan,p.count*sizeof(Mark));}")
    files["game.cpp"]=game.encode()
    for name in ("edge13.hpp","cutlog13.hpp"):
        # Preserve the measured translation unit's terminating empty line.
        files[name]=(D/name).read_bytes().rstrip(b"\r\n")+b"\n\n"
    lines=["#pragma once","namespace study {","struct EdgeSite {int x,z,ux,uz,vx,vz,shape,alt;};","constexpr EdgeSite edgeSites[]={"]
    for i,site in enumerate(sites):
        shape=2 if i==9 else int(i in (4,5,6,7))
        lines.append("    {"+",".join(map(str,site["origin"]+site["axes"]+[shape,site["height"]]))+"},")
    lines+=["};","constexpr int edgePoints[3][5][2]={"]
    for name in ("sideWaypoints","cornerWaypoints","reserveCornerWaypoints"):
        lines.append("    {"+",".join("{%d,%d}"%tuple(p) for p in spec[name])+"},")
    lines+=["};","}"]
    files["sites13.hpp"]=("\n".join(lines)+"\n").encode()
    return baseline,pre,files

def build(arm,strategy,logger,render,route_transform=None):
    dest=WORK/"builds"/arm
    folder=WORK/"build"/arm
    if (dest/"build.json").exists():
        raise FileExistsError(dest)
    src=folder/"src"
    (src/"ee").mkdir(parents=True,exist_ok=True)
    b,pre,files=source(strategy,logger,render)
    if route_transform:
        files["pilot.hpp"]=route_transform(files["pilot.hpp"])
    for k,data in files.items():(src/k).write_bytes(data)
    shutil.copyfile(src/"game.cpp",src/"h5.cpp")
    media=Path(os.environ["H9_MEDIA"])
    data=(OLD/"media/base.f32").read_bytes()+bytes(60)
    if render:data+=(media/"scene.bin").read_bytes()+(media/"anchor170.f32").read_bytes()
    assert hashlib.sha256(data).hexdigest()==load(BASE/"results"/("B" if render else "terrain12")/"build.json")["input"]
    (src/"ee/replay.bin").write_bytes(data)
    native.D=src
    native.SOURCES=sorted(files)
    dest.mkdir(parents=True,exist_ok=True)
    rec=native.build(folder,12,3,int(logger==2),dest/"H6.elf")
    rec.update({k:b[k] for k in ("variant","opt","policy","options","objects","entry","links","fence")})
    rec.update(logger=logger,render=render,preamble=pre,edgeStrategy=strategy,anchors=b["anchors"] if render else None,
        scene=b["scene"] if render else None,revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=D,text=True).strip())
    save(dest/"build.json",rec)
    save(dest/"map.json",layout(folder))
    lab.keep(arm)
    print(arm,rec["elf"],flush=True)

if __name__=="__main__":
    import sys
    for job in sys.argv[1:]:
        arm,*options=job.split(":")
        build(arm,*map(int,options))
