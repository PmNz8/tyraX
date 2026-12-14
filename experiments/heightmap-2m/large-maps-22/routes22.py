"""Short cache checks, paired counters, snapshots and one final campaign."""
from pathlib import Path
import argparse
import sys
import build22

BEND = ([(1660,1),(318,1,1),(1660,1)], dict(x=18624,z=12982,height=18,speed=40,yaw=45,energy=100))
LOW = ([(1820,1,0,-.8),(324,1,1,-.8),(1820,1,0,-.8)], dict(x=18624,z=12982,height=7,speed=40,yaw=45,energy=100))
VALLEY = ([(1160,1,0,-.8),(324,1,1,-.8),(1160,1,0,-.8)], dict(x=19226,z=13371,height=7,speed=40,yaw=2,energy=100))
CACHE = {"bend": BEND, "low-bend": LOW, "valley": VALLEY}


def jobs(mode, rt, moves):
    if mode == "cache":
        for key,(route,options) in CACHE.items():
            yield key,route,options,3,0,0
    elif mode == "profile":
        yield "straight", [(760,1,0,-.8)], LOW[1],3,0,0
        for key,route,options,part in rt.views([176],(3,)):
            if key=="village176":
                yield key,route,options,part,0,0
    elif mode == "geometry":
        yield "pilot-proof",rt.PILOT,{},3,83,0
        # Low, short-range and intermediate, dense downward sweep.
        for key,route,options,part in rt.views([5,176],(3,)):
            if key in ("forest5","village176"):
                yield key+"-proof",route,options,part,23,0
    elif mode == "pictures":
        yield "pilot-film",rt.PILOT,{},3,0,4
        yield "forest",rt.SWEEP,dict(x=31291,z=7734,yaw=195,height=96),3,0,40
        yield "hunt",rt.HUNT,rt.BIRDS["raven"],3,0,12
    else:
        for key,route,options,part in rt.cases(moves,False):
            yield key,route,options,part,0,0


def run(a):
    sys.path[:0]=[str(root/"src") for root in (a.cirrus,a.kestrel,a.talon)]
    import fly19, routes21 as rt
    from campaign20 import MOVES, duration, script
    fly19.NAME=build22.NAME
    runtime=fly19.runtime
    def unattended(*args):
        # The isolated VM may receive the desktop's P or Esc at startup.
        # These runs have a guest script and need no interactive hotkeys.
        exe,data=runtime(*args)
        path=data/"PCSX2/inis/PCSX2.ini"
        cfg=fly19.cfg()
        cfg.read(path,encoding="utf-8-sig")
        for key in ("TogglePause","OpenPauseMenu"):
            cfg["Hotkeys"][key]=""
        with path.open("w",encoding="utf-8") as file:
            cfg.write(file)
        return exe,data
    fly19.runtime=unattended
    def job(key,cfg,keys=""):
        if a.only and key not in a.only:
            return
        dest=a.area/"runs"/a.arm/key
        if (dest/"H6.done").exists():
            assert (dest/"H6.cfg").read_text().strip()==cfg
            if keys:
                assert (dest/"T19.cfg").read_text().strip()==keys.strip()
            return
        fly19.run(a.area,a.rush,a.ini,a.arm,key,cfg,keys,a.image)
    for key,route,options,part,detail,photo in jobs(a.mode,rt,MOVES):
        job(key,f"29 7168 1 {duration(route)+110} 0 {detail} 1 {part} 10 {photo}",script(route,**options))
    if a.mode=="final":
        for key,cfg in rt.HISTORY.items():
            job(key,cfg)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("area","rush","talon","kestrel","cirrus","ini","image"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("arm")
    p.add_argument("mode",choices=("cache","profile","geometry","pictures","final"))
    p.add_argument("--only",nargs="+")
    run(p.parse_args())
