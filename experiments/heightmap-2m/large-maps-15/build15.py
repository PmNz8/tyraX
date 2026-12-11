"""Assemble stage 15 from authenticated integrated A14 source for every instrumentation level."""
import sys
import lab15 as lab
import build14
from build13 import change
from lab15 import D,WORK,OLD,load,save,base

original=build14.sources

def selector(data,mode):
    if mode=="base":return data
    if mode in ("pitch55","late55"):
        high="std::clamp((pitch-57.)*.25,0.,1.)" if mode=="pitch55" else "std::clamp((pitch-58.)/3.,0.,1.)*std::clamp((h-80.)*.25,0.,1.)"
        return change(data.decode(),"double reach=0.4*","const double lead15=.4+.15*"+high+";\n            double reach=lead15*").encode()
    leads={"lead55":".55","lead60":".60","lead65":".65","lead80":".80","lead100":"1.0","lead120":"1.2"}
    return change(data.decode(),"double reach=0.4*","double reach="+leads[mode]+"*").encode()

def prepare(execution,selection,routes,gs,pad):
    def sources(variant,logger,render,contact,unused):
        film=routes.startswith("film-")
        routeMode=routes.removeprefix("film-")
        route14={"ordinary":"historical","extended":"recovery","return":"return","profile":"profile",
                 "long-stop":"historical","long-log":"historical","return-stop":"return"}[routeMode]
        if logger==2 and routeMode=="ordinary":route14="recovery"
        b,pre,f=original(5,logger,render,1,"global-"+route14)
        if routeMode=="ordinary" and (render or not logger):
            key=("finalPlay" if not logger else "finalProof" if logger==2 else "finalLive") if render else "finalBare"
            expected=load(lab.PARENT/"results/SOURCES.json")["builds"][key]["source"]
            import hashlib
            archived=f if render else original(5,logger,render,0,"global-"+route14)[2]
            assert {k:hashlib.sha256(v).hexdigest() for k,v in archived.items()}==expected
        f["picker.hpp"]=selector(f["picker.hpp"],selection)
        if execution!="base":
            import execution15
            execution15.apply(f,execution)
        game=f["game.cpp"].decode()
        if film:
            assert logger in (1,2)
            game=change(game,"#if (H10_FLAGS & 128) && (H7_LOG==1 || H7_LOG==2)","#if H7_LOG==1 || H7_LOG==2")
        if routes=="long-log":
            game=change(game,"reportBuffer[14*1024*1024]","reportBuffer[16*1024*1024]")
        if routes in ("long-stop","return-stop","long-log"):
            game=change(game,"    for(U k=0;!route||k<frames+prepare;k++){","    U finalStop15=0;\n    for(U k=0;!route||k<frames+prepare;k++){")
            game=change(game,"        else jump=a.control(route==10?4:route,i,dt);","""        else if(a.loop&&a.distance>=a.finishDistance()){
            a.vx=a.vz=0.;a.targetX=a.x;a.targetZ=a.z;a.nextDistance=a.distance;
        }else jump=a.control(route==10?4:route,i,dt);""")
            game=change(game,"        if(a.course&&a.distance>=a.finishDistance())break;",
                "        if(a.course&&a.distance>=a.finishDistance()&&(!a.loop||++finalStop15>=321))break;")
        if routeMode=="extended":
            f["routes15.hpp"]=(D/"routes15.hpp").read_bytes()
            game=change(game,'#include "tour14.hpp"','#include "tour14.hpp"\n#include "routes15.hpp"')
            game=change(game,"route>54","route>58")
            game=change(game,"    if(route>=50)sweep.start","    Stage15Tour stage15;\n    if(route>=55)stage15.start(a,route);\n    else if(route>=50)sweep.start")
            game=change(game,"        if(route>=50)sweep.update","        if(route>=55)stage15.update(a,route,arrival.pending,dt);\n        else if(route>=50)sweep.update")
        if gs:
            f["config.hpp"]=change(f["config.hpp"].decode(),"#define H10_FLAGS 799","#define H10_FLAGS 831").encode()
            if gs>=2:f["config.hpp"]=change(f["config.hpp"].decode(),"#define H12_FENCE 0","#define H12_FENCE 1").encode()
            if gs==3:game=change(game,"#if H12_FENCE>=2\n        if(k%120==0", "#if H12_FENCE\n        if(k%120==0")
        if pad:
            probe=(D/"pad15.inc").read_text()
            game=change(game,"        if(route==27&&k%24==0)",probe+"\n        if(route==27&&k%24==0)")
        f["game.cpp"]=game.encode()
        return b,pre,f
    return sources

def build(spec):
    arm,execution,selection,logger,render,routes,gs,pad=spec.split(":")
    old,keep=build14.sources,base.lab.keep
    build14.sources=prepare(execution,selection,routes,int(gs),int(pad))
    base.lab.keep=lambda _:None
    try:build14.build(arm,5,int(logger),int(render),1,"global-historical")
    finally:build14.sources,base.lab.keep=old,keep
    path=WORK/"builds"/arm/"build.json"
    rec=load(path)
    if int(gs)>=2:rec["fence"]=int(gs)-1
    rec.update(stage15=dict(execution=execution,selection=selection,routes=routes,gs=int(gs),pad=int(pad)))
    save(path,rec);base.lab.keep(arm)
if __name__=="__main__":
    for job in sys.argv[1:]:build(job)
