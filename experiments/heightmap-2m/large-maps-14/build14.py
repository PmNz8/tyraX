"""Build from the exact per-file B13 manifest; keep archived and extended controls distinct."""
import hashlib
import subprocess
import sys
from lab14 import *
import build13
from build13 import change
import eastreturn13

def replace(files,name,fn):
    files[name]=fn(files[name].decode()).encode()

def include(name):
    return (D/name).read_text().rstrip()+"\n"

def sources(variant, logger, render, contact, routes):
    baseline,pre,files=build13.source(11,logger,render)
    historical=load(PREV/"results/SOURCES.json")["builds"][
        ("play" if logger==0 else "proof" if logger==2 else "B13") if render else
        ("terrainMinB" if not logger else "terrainTimeB")]
    for name,value in files.items():
        assert hashlib.sha256(value).hexdigest()==historical["source"][name],name
    if routes.startswith(("global-","overlap-")):
        import footprint14
        mode,routes=routes.split("-",1)
        files["picker.hpp"]=footprint14.apply(files["picker.hpp"],mode)
    if routes in ("extended","recovery"):
        tour=include("tour14.hpp")
        if routes=="recovery":
            tour=change(tour,"278.,158.","278.,158.,20137.")
            tour=change(tour,"302.,34.","302.,34.,15259.")
            tour=change(tour,"route==50?0.","route==54?-33.75:route==50?0.")
            tour=tour.replace("route<=51","(route<=51||route==54)")
        files["tour14.hpp"]=tour.encode()
        game=files["game.cpp"].decode()
        game=change(game,'#include "edge13.hpp"','#include "edge13.hpp"\n#include "tour14.hpp"')
        game=change(game,"route>49","route>54" if routes=="recovery" else "route>53")
        game=change(game,"    if(route>=30)tour.start","    SweepTour sweep;\n    if(route>=50)sweep.start(a,route);\n    else if(route>=30)tour.start")
        game=change(game,"        if(route>=30)tour.update","        if(route>=50)sweep.update(a,route,arrival.pending,dt);\n        else if(route>=30)tour.update")
        files["game.cpp"]=game.encode()
    if routes=="return": files["pilot.hpp"]=eastreturn13.driver(files["pilot.hpp"])
    if variant:
        surface=files["surface.hpp"].decode()
        surface=change(surface,"    void linkEdges(){",include("links14.hpp")+"    void linkEdges(){")
        surface=change(surface,"if(!sameSet)linkEdges();","if(!sameSet){linkEdges();linkChildren();}")
        surface=change(surface,"        I k=nodeAt(e,i,j);\n        if(k>=0){",
            "        I child=childSlot(source,e,i,j);\n        I k=includedRatio(child)>1?remap[child]:-1;\n        if(k>=0){")
        start=surface.index("        bool direct=(H10_FLAGS")
        end=surface.index("#if H10_FLAGS & 128",start)
        surface=surface[:start]+include("leaf14.inc")+surface[end:]
        prefix=files["prefix.hpp"].decode()
        prefix=change(prefix,"I t=s.at(e,i,j),end=", "I t=s.childSlot(owner,e,i,j),end=")
        a=prefix.index("    if(mask){");b=prefix.index("    if(t>=0)",a)
        files["prefix.hpp"]=(prefix[:a]+include("prefix14.inc")+prefix[b:]).encode()
        if variant==2:
            surface=change(surface,"    double dx=0","    struct SavedLeaf {U key,shape; I frame,offset,count;};\n    SavedLeaf previousLeaf[81+4*Max]{};\n    Record* previousBank=nullptr;\n    bool permitRead=false;\n    double dx=0")
            surface=change(surface,"        if(c.reset){","        permitRead=!c.reset;\n        if(c.reset){\n            for(auto& entry:previousLeaf)entry.frame=-1;\n        }\n        if(c.reset){")
            surface=change(surface,"        if constexpr(Stats)m.stored+=32",include("reuse14.inc")+"        if constexpr(Stats)m.stored+=32")
            surface=change(surface,"        if(full)last.count=m.sent-last.offset;\n#endif","        if(full)last.count=m.sent-last.offset;\n#endif\n        if(cacheable)last.count=m.sent-beginTriangle;")
            surface=change(surface,"        if constexpr(!Stats)return;\n        m.packets=", "        previousBank=stream;permitRead=false;\n        if constexpr(!Stats)return;\n        m.packets=")
        if variant==3:
            marker="        for(I z=0;z<4;z++)for(I x=0;x<4;x++){\n#if H5_DIRECT"
            surface=change(surface,marker,include("grid14.inc")+marker)
        if variant==4:
            surface=change(surface,'#include "visibility.hpp"','#include "visibility.hpp"\n'+include("bounds14.inc"))
            surface=change(surface,"linkEdges();linkChildren();","linkEdges();linkChildren();boundsDirty=true;")
            prefix=files["prefix.hpp"].decode()
            a=prefix.index("void range(");b=prefix.index("if(mask){",a)
            prefix=prefix[:a]+include("range14.inc")+prefix[b:]
            prefix=change(prefix,"2*j+b,end,t);","2*j+b,end,t,planes,inside);")
            prefix=change(prefix,"    std::fill_n(delta","    s.refreshBounds();\n    std::fill_n(delta")
            files["prefix.hpp"]=prefix.encode()
        if variant==5:
            vis=files["visibility.hpp"].decode()
            vis=change(vis,"    for(I i=0;i<2;i++)for(I j=0;j<2;j++){","    for(I c=0;c<4;++c)certificate[slot*4+c].travel=0;\n    for(I i=0;i<2;i++)for(I j=0;j<2;j++){")
            vis=change(vis,"U classify(I X",include("cert14.inc")+"U classify(I X")
            vis=change(vis,"    I active=0;","""    const bool certifyTile=useCertificates && key>=0 && zone>0 && cam.all==2;
    float gap=1e9f;
    if(certifyTile){
        const auto& c=certificate[key];
        if(c.epoch==viewEpoch && std::abs(c.x-clip.x)+std::abs(c.y-clip.y)+std::abs(c.z-clip.z)<c.travel)
            return c.mask;
    }
    I active=0;""")
            vis=change(vis,"            if(mid+ext+p.y*(p.y<0?low:high) < -band)return 0;","""            float upper=mid+ext+p.y*(p.y<0?low:high);
            if(upper < -band){if(certifyTile)saveMask(key,0,-upper);return 0;}""")
            vis=change(vis,"<=band)active|=1<<j;","<=band)active|=1<<j;\n            else if(certifyTile)gap=std::min(gap,mid-ext+p.y*(p.y<0?high:low));")
            vis=change(vis,"    if(!active&&zone>0)return 65535;","""    if(!active&&zone>0){if(certifyTile)saveMask(key,65535,gap);return 65535;}
    if(certifyTile)return certify(active,gap,key,X,Z,size,lo,hi,row);""")
            files["visibility.hpp"]=vis.encode()
            budget=files["budget.hpp"].decode()
            budget=change(budget,"    void submit(bool protect){","    void submit(bool protect){\n        s.startView(s.cam);")
            files["budget.hpp"]=change(budget,"        order();indexCosts();","        s.useCertificates=s.stableAngle>=2;\n        order();indexCosts();").encode()
        files["surface.hpp"]=surface.encode()
    if routes=="profile":
        import profile14
        profile14.apply(files)
    if contact:
        import contact14
        contact14.apply(files)
    return baseline,pre,files

def build(arm, variant, logger, render, contact=0, routes="historical"):
    dest=WORK/"builds"/arm
    if (dest/"build.json").exists():raise FileExistsError(dest)
    folder=WORK/"build"/arm
    src=folder/"src";(src/"ee").mkdir(parents=True,exist_ok=True)
    b,pre,files=sources(variant,logger,render,contact,routes)
    for name,data in files.items():(src/name).write_bytes(data)
    shutil.copyfile(src/"game.cpp",src/"h5.cpp")
    media=Path(os.environ["H9_MEDIA"])
    data=(build13.OLD/"media/base.f32").read_bytes()+bytes(60)
    if render:data+=(media/"scene.bin").read_bytes()+(media/"anchor170.f32").read_bytes()
    assert hashlib.sha256(data).hexdigest()==load(PREV/"results/SOURCES.json")["builds"]["B13" if render else "terrainTimeB"]["input"]
    (src/"ee/replay.bin").write_bytes(data)
    native=build13.native
    native.D=src;native.SOURCES=sorted(files)
    dest.mkdir(parents=True,exist_ok=True)
    rec=native.build(folder,12,3,int(logger==2),dest/"H6.elf")
    rec.update({k:b[k] for k in ("variant","opt","policy","options","objects","entry","links","fence")})
    rec.update(logger=logger,render=render,preamble=pre,edgeStrategy=11,budgetVariant=variant,dragonFix=contact,
        routes=routes,anchors=b["anchors"] if render else None,scene=b["scene"] if render else None,
        revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=D,text=True).strip())
    save(dest/"build.json",rec);save(dest/"map.json",build13.layout(folder));base.lab.keep(arm)
    print(arm,rec["elf"],flush=True)

if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,v,logger,render,contact,routes=job.split(":")
        build(arm,int(v),int(logger),int(render),int(contact),routes)

