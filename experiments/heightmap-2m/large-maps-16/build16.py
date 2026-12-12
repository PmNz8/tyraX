"""Apply a small scene overlay to authenticated PR 23 units and compile with its EE kit."""
import subprocess
import zipfile
from lab16 import *
import build13
import ee_build

ee_build.D=GATE/"kit/large-maps-4"
CONSTANTS=GATE/"kit/large-maps-6/media/base.f32"


def change(data,old,new):
    assert data.count(old)==1,old
    return data.replace(old,new)


def span(data,start,end,instead):
    i=data.index(start)
    return data[:i]+instead+data[data.index(end,i):]


def scene16(scene):
    scene=span(scene,"struct StaticVertex","template<I Size>",'#include "library16.hpp"\n')
    scene=span(scene,"#if (H10_FLAGS & 4)","        delete texture;",'''        if(texture){
            texture->core->data=nullptr;
            if(texture->clut)texture->clut->data=nullptr;
        }
''')
    scene=change(scene,"void init(const B* pixels,const char* label)","void init(const B* pixels,const char* label,const B* palette=nullptr)")
    scene=span(scene,"#if (H10_FLAGS & 4)","        texture=new",'''        assert(!(U(pixels)&63));
        data.data=const_cast<B*>(pixels);
        if(palette){
            assert(!(U(palette)&63));
            data.bpp=Tyra::bpp8;
            data.clutWidth=data.clutHeight=16;
            data.clut=const_cast<B*>(palette);
        }
''')
    scene=span(scene,"    U reused=","    void animate(",'#include "scene16.inc"\n')
    scene=span(scene,"    float anchor(","    void prepare(",'#include "buildings16.inc"\n')
    scene=change(scene,"            if(!(k%64))crc=crc32(crc,b.texture->core->data,262144);",'''            if(!(k%64)){
                auto pal=b.texture->clut;
                crc=crc32(crc,b.texture->core->data,pal?65536:262144);
                if(pal)crc=crc32(crc,pal->data,1024);
            }''')
    return change(scene,"        if(active&2)village.send();",'''        if(active&2){
            village.send();
#if H16_FLOW==3
            tx::pipe.core.flushDeferred();
#endif
#if H16_LOG
            counts.submit=tx::stamp()-t;
#endif
        }''')


def video(game):
    return span(game,"#if (H10_FLAGS & 128) &&","    for(U y=0;y<448;",'''    // A retained terrain bank is live across flips.
    alignas(64) static B band[448*16*4];
''')


def cases(game):
    game=change(game,'#include "tour14.hpp"','#include "tour14.hpp"\n#include "routes16.hpp"')
    game=change(game,"if(route>58||","if(route>83||")
    game=change(game,"    if(route>=55)stage15.start",'''    SettlementTour settlement;
    if(route>=59)settlement.start(a,route);
    else if(route>=55)stage15.start''')
    return change(game,"        if(route>=55)stage15.update",'''        if(route>=59)settlement.update(a,route,arrival.pending,dt);
        else if(route>=55)stage15.update''')


def driver(game,paired):
    if paired:
        game=change(game,"        if(capture&&(photos>1000?k%(photos-1000)==0:i>=0&&i%photos==0))photograph(k);",'''        if(capture&&scene.switched&&k>=150&&!(retained&1)){
            printf("H16 exposure=%u\\n",k);
            photograph(k);
        }''')
    game=change(game,"        fclose(f);\n    }\n    if(route>",'''        fclose(f);
    }
#if H16_TRIAL
    trial16=policy/100;policy%=100;
    if(trial16>9)fail(53,0);
#endif
    if(route>''')
    game=change(game,"    scene.init(input+66624,inputEnd-input-66624,parts);",'''    U sceneStart=stamp();
    scene.init(input+66624,inputEnd-input-66624,parts);
    U sceneTicks=stamp()-sceneStart;
    printf("H16 init=%u actor=%u village=%u cap=%u groups=%u sites=%u trial=%u\\n",
        sceneTicks,U(sizeof(scene.actor)),U(sizeof(scene.village)),U(H16_CAP),n16_groups,n16_sites,trial16);''')
    game=change(game,"        write(logFile,span,sizeof(span));","        scene.record16(k);\n        write(logFile,span,sizeof(span));")
    game=change(game,"    if(fwrite(reportBuffer,1,usedBytes,logFile)","    save16();\n    if(fwrite(reportBuffer,1,usedBytes,logFile)")
    return game


def load_units(parent):
    d=PARENT/"results"
    index=read_json(d/"SOURCES.json")
    b=index["builds"][parent]
    assert sha(d/"source.zip")==index["archive"]
    assert sha(d/parent/"build.json")==b["receipt"]
    with zipfile.ZipFile(d/"source.zip") as z:
        units={p:z.read(h+"/"+p) for p,h in b["source"].items()}
    assert all(hashlib.sha256(v).hexdigest()==b["source"][p] for p,v in units.items())
    return units,read_json(d/parent/"build.json")


def sources(parent,mode,cap,flow,catalogue):
    units,b=load_units(parent)
    game=units["game.cpp"].decode()
    pre=b["preamble"]
    if mode!="exact":
        game=video(game)
        if "routes15.hpp" in units:
            game=cases(game)
            units["routes16.hpp"]=(D/"routes16.hpp").read_bytes()
    if mode in ("trial","play","paint","current","prior","ink"):
        assert b["render"]
        paired=mode in ("current","prior")
        pre+=f"#define H16_CAP {cap}\n#define H16_TRIAL {int(mode in ('trial','ink') or paired)}\n#define H16_PAINT {int(mode in ('paint','ink'))}\n#define H16_FLOW {flow}\n"
        pre+=f"#define H16_PAIR {int(paired)}\n#define H16_LAG {int(mode=='prior')}\n"
        dictionary=catalogue in ("packed","anchored")
        pre+=f"#define H16_DICT {int(dictionary)}\n"
        units["config.hpp"]=change(units["config.hpp"].decode(),b["preamble"],pre).encode()
        game=driver(game,paired)
        units["scene.hpp"]=scene16(units["scene.hpp"].decode()).encode()
        for name in ("library16.hpp","scene16.inc","buildings16.inc"):
            units[name]=(D/name).read_bytes()
        units["world16.hpp"]=(WORK/"assets"/("packed.hpp" if dictionary else "world16.hpp")).read_bytes()
    else:assert mode in ("exact","control")
    units["game.cpp"]=game.encode()
    return units,b,pre


def build(arm,parent,mode="play",cap="3136",flow="3",catalogue="default"):
    dest=WORK/"builds"/arm
    folder=WORK/"build"/arm
    if (dest/"build.json").exists():raise FileExistsError(dest)
    if mode=="exact":
        pin=read_json(PARENT/"results/SOURCES.json")["builds"][parent]
        if parent in ("B15","minB") and (GATE/"replay/builds"/parent/"H6.elf").exists():
            dest.mkdir(parents=True,exist_ok=True)
            for f in ("H6.elf","build.json","map.json"):
                shutil.copyfile(GATE/"replay/builds"/parent/f,dest/f)
        else:
            subprocess.run([sys.executable,"-B",GATE/"kit/large-maps-12/restore12.py",parent,
                            dest,"--source",PARENT/"results"],check=True)
        for f,key in (("H6.elf","elf"),("build.json","receipt"),("map.json","layout")):
            assert sha(dest/f)==pin[key]
        baseline.base.lab.keep(arm)
        print("Control",arm,pin["elf"],flush=True)
        return
    src=folder/"src";(src/"ee").mkdir(parents=True,exist_ok=True)
    units,b,pre=sources(parent,mode,int(cap),int(flow),catalogue)
    for name,data in units.items():write(src/name,data)
    shutil.copyfile(src/"game.cpp",src/"h5.cpp")
    data=CONSTANTS.read_bytes()+bytes(60)
    if b["render"]:data+=(MEDIA/"scene.bin").read_bytes()+(MEDIA/"anchor170.f32").read_bytes()
    assert hashlib.sha256(data).hexdigest()==b["input"]
    settlements=mode not in ("control","exact")
    if settlements:
        log=RESULTS/("world.json" if catalogue=="default" else f"catalogues/{catalogue}.json")
        filename="library.bin" if catalogue=="default" else catalogue+".bin"
        library=(WORK/"assets"/filename).read_bytes()
        assert hashlib.sha256(library).hexdigest()==read_json(log)["library"]
        data=data[:66624]+library
    write(src/"ee/replay.bin",data)
    native=build13.native
    native.D=src;native.SOURCES=sorted(units)
    dest.mkdir(parents=True,exist_ok=True)
    rec=native.build(folder,12,3,b["validation"],dest/"H6.elf")
    for field in ("library","sdk","headers","compiler","gcc","compilerTarget"):
        assert rec[field]==b[field],field
    rec.update({k:b[k] for k in ("variant","opt","policy","options","objects","entry","links","fence",
                                 "logger","render","edgeStrategy","budgetVariant","dragonFix","routes","scene","anchors")})
    if settlements:
        rec.update(scene=sha(WORK/"assets"/filename),anchors=None,catalogue16=catalogue,
                   objects=read_json(log)["sizes"]["sites"])
    rec.update(preamble=pre,parent16=parent,mode16=mode,cap16=int(cap) if settlements else None,flow=int(flow),settlements=settlements,
               revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=D,text=True).strip())
    save_json(dest/"build.json",rec)
    save_json(dest/"map.json",build13.layout(folder))
    baseline.base.lab.keep(arm)
    print(arm,rec["elf"],flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        build(*job.split(":"))
