"""Serial nominal optical qualification. Each parity switches the A/B order."""
import sys
from lab13 import *

def pair(label,arms,reverse=False):
    for arm in arms[::-1] if reverse else arms:
        lab12.launch(arm,label)

def recorded_speed(site):
    return site+"-"+str(next(s["speed"] for s in sites if s["name"]==site))

def group(name):
    if name in ("short","terrain","long"):
        repeats=3 if name=="short" else 2
        for rep in range(1,repeats+1):
            for speed in ((20,40) if rep%2 else (40,20)):
                route=("long" if name=="long" else "speed")+str(speed)
                if name=="terrain":
                    label=f"{route}-q{rep}_10_1_0"
                    arms=("terrainTimeA","terrainTimeB")
                else:
                    label=f"{route}-q{rep}_10_1_3";arms=("A12","B13")
                pair(label,arms,(rep%2==0)^(speed==40))
    elif name in ("open","holdout"):
        for i,s in enumerate(sites[:8]):
            if bool(s.get("holdout"))!=(name=="holdout"):continue
            label=f"{s['name']}-{s['speed']}-q1_10_1_3"
            pair(label,("A12r","B13"),bool(i%2))
    elif name=="world":
        for i,label in enumerate(["border-qf_10_1_3","blind-qf_10_1_3","slope-qf_10_1_3","ridge-qf_10_1_3",
                "reserve_10_0_0","pivot-qf_10_1_3","pad_10_1_3","relocate_10_1_3","revisit_10_1_3",
                "pressure_10_1_3","fault_10_1_3"]):
            pair(label,("A12","B13"),bool(i%2))
    elif name.startswith("repeat="):
        for i,site in enumerate(name.split("=")[1].split(",")):
            speed=next(s["speed"] for s in sites if s["name"]==site)
            pair(f"{site}-{speed}-q2_10_1_3",("A12r","B13"),bool(i%2))
    elif name.startswith("hard="):
        site=name.split("=")[1]
        for rep in (1,2):
            for speed in ((20,40) if rep==1 else (40,20)):
                pair(f"{site}-{speed}-q{rep}_10_1_0",("terrainTimeA","terrainTimeB"),(speed==40)^(rep==2))
    elif name.startswith("memory="):
        west,corner=name.split("=")[1].split(",")
        for parts,arms in ((3,("minimalA","play")),(0,("terrainMinA","terrainMinB"))):
            for i,case in enumerate(("start","relocate","revisit",recorded_speed(west),recorded_speed(corner),"long40","border")):
                pair(f"{case}-mem_10_1_{parts}",arms,bool(i%2))
    elif name.startswith("witness="):
        west,corner=name.split("=")[1].split(",")
        for case in ("border-qf",recorded_speed(west)+"-proof",recorded_speed(corner)+"-proof","revisit","reserve","pressure","relocate","speed40"):
            parts,cam=(0,0) if case in ("pressure","reserve") else (3,1)
            lab12.launch("proof",f"{case}_10_{cam}_{parts}")
    elif name.startswith("film="):
        west,corner=name.split("=")[1].split(",")
        for case in ("border-qf",recorded_speed(west)+"-film",recorded_speed(corner)+"-film"):
            # Every sixth update. The normal timer sets are separate from readback.
            lab12.launch("B13",f"{case}_10_1_3_1006")
    else:raise ValueError(name)
if __name__=="__main__":
    for job in sys.argv[1:]:
        print("BEGIN",job,flush=True)
        group(job)
        print("DONE",job,flush=True)

