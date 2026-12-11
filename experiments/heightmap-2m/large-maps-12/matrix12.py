"""Fixed serial order. Run reduction and encoding only after a group has finished."""
from lab12 import *

def pair(label,reverse=False,arms=("A","B")):
    for arm in (arms[::-1] if reverse else arms):
        launch(arm,label)

def group(name):
    if name=="short":
        for rep in [1,2,3]:
            for speed in ([20,40] if rep%2 else [40,20]):
                pair(f"speed{speed}-{rep}_10_1_3",(rep%2==0)^(speed==40))
    elif name=="terrain":
        for rep in [1,2]:
            for speed in ([20,40] if rep==1 else [40,20]):
                pair(f"speed{speed}-t{rep}_10_1_0",(rep==2)^(speed==40))
    elif name=="long":
        for rep in [1,2]:
            for speed in ([20,40] if rep==1 else [40,20]):
                pair(f"long{speed}-{rep}_10_1_3",(rep==2)^(speed==40))
    elif name=="world":
        for k,label in enumerate(["start_10_1_3","blind_10_1_3","flight_10_0_0","diagonal_10_0_0",
                "reserve_10_0_0","pivot_10_0_0","pivot_10_1_3","mix_10_1_3","pad_10_1_3",
                "pressure_10_1_3","fault_10_1_3","relocate_10_1_3"]):
            pair(label,bool(k%2))
        for k,site in enumerate(["slope","ridge","border"]):
            pair(site+"-q_10_1_3",bool(k%2),("sourceA","B"))
    elif name=="memory":
        for arm in ["play","terrain12"]:
            parts=3 if arm=="play" else 0
            camera=1 if arm=="play" else 0
            for case in ["start","blind","relocate","border","revisit","speed20","speed40"]:
                launch(arm,f"{case}_10_{camera}_{parts}")
        launch("release11","start_10_1_3","relocate_10_1_3","speed40_10_1_3")
        launch("terrain11","speed20_10_0_0","speed40_10_0_0")
        launch("B","revisit_10_1_3")
    elif name=="witness":
        for label in ["reserve_10_0_0","start_10_1_3","blind_10_1_3","revisit_10_1_3","border_10_1_3",
                      "pad_10_1_3","pressure_10_1_3","fault_10_1_3","speed40_10_1_3"]:
            launch("proof",label)
        launch("witness11","reserve_10_0_0","speed40_10_1_3")
    elif name=="films":
        for arm,case in [("A","blind_10_1_3_1002"),("B","blind_10_1_3_1002"),
                         ("sourceA","slope_10_1_3_1002"),("B","slope_10_1_3_1002"),("B","pad_10_1_3_2"),("B","border_10_1_3_1002")]:
            launch(arm,case)
    elif name=="fence":
        pair("long20-probe_10_1_3",False,("probeA","probeB"))
        pair("journey_10_1_3",True,("probeA","probeB"))
    else:
        raise ValueError(name)
if __name__=="__main__":
    for name in sys.argv[1:]:
        print("BEGIN",name,flush=True)
        group(name)
        print("DONE",name,flush=True)
