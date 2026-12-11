"""Serial optical campaign. Preserve receipts and alternate the first arm across matched repeats."""
from lab14 import *
import timing14

def pair(label,left,right,reverse=False):
    for arm in ((right,left) if reverse else (left,right)):launch(arm,label)

def hardest():
    metrics={"side":[],"corner":[]}
    for i,site in enumerate(base.sites[:8]):
        label=f"{site['name']}-{site['speed']}-q1_10_1_3"
        rec=timing14.reduce("B14",label);v=rec["groups"]["visible"]["service"]
        metrics["side" if i<4 else "corner"].append(dict(name=site["name"],label=label,p95=v["p95"],mean=v["mean"]))
    answer={k:max(g,key=lambda r:(r["p95"],r["mean"])) for k,g in metrics.items()}
    save(RESULTS/"hardest14.json",dict(**answer,all=metrics))
    return [answer[k]["label"] for k in ("side","corner")]

def run(group):
    if group=="nw":
        for rep in (1,2):
            for speed in ((20,40) if rep==1 else (40,20)):
                pair(f"nw-{speed}-q{rep}_10_1_0","terrainA","terrainB",(rep==2)^(speed==40))
    elif group=="edges":
        for i,s in enumerate(base.sites[:8]):
            pair(f"{s['name']}-{s['speed']}-q1_10_1_3","A13","B14",i%2)
        for i,label in enumerate(hardest()):pair(label.replace("-q1_","-q2_"),"A13","B14",not i)
    elif group=="fresh":
        for i,name in enumerate(CASES):pair(name+"-q1_10_1_3","A13x","B14x",i%2)
    elif group=="short":
        for parts,count,left,right in ((3,3,"A13","B14"),(0,2,"terrainA","terrainB")):
            for rep in range(1,count+1):
                for v in ((20,40) if rep%2 else (40,20)):
                    pair(f"speed{v}-q{rep}_10_1_{parts}",left,right,(rep%2==0)^(v==40))
    elif group=="long":
        for v in (20,40):pair(f"long{v}-q1_10_1_3","A13","B14",v==40)
        pair("long40-east_10_1_3","eastReturnA","eastReturnB",False)
    elif group=="state":
        for i,label in enumerate(("border-q1_10_1_3","relocate_10_1_3","revisit_10_1_3","pressure_10_1_0",
                "fault_10_1_3","pad_10_1_3","reserve_10_0_0","pivot-q1_10_1_3","slope-q1_10_1_3","ridge-q1_10_1_3","blind-q1_10_1_3")):
            pair(label,"A13","B14",i%2)
    elif group=="witness":
        for i,name in enumerate(("nw-40","border","pressure")):
            parts=0 if name=="pressure" else 3
            pair(f"{name}-w_10_1_{parts}","witnessA","witnessB",i%2)
        for name in CASES:launch("witnessX",name+"-w_10_1_3")
    elif group=="integrated":
        side,corner=hardest()
        for case in (side,corner,"nw-20-q1_10_1_3","border-q1_10_1_3","pad_10_1_3","speed40-q1_10_1_3"):
            launch("B14",case);launch("live",case)
        for name in ("sideband","cornerband","turncut"):launch("liveX",name+"-q1_10_1_3")
        launch("liveProof","nw-40-live_10_1_3")
    elif group=="memory":
        side,corner=hardest()
        cases=("start","relocate","revisit","pressure",side.split("-q")[0],corner.split("-q")[0],"long40")
        for parts,left,right in ((3,"minimalA","play"),(0,"terrainMinA","terrainMinB")):
            for i,case in enumerate(cases):pair(f"{case}-mem_10_1_{parts}",left,right,i%2)
    elif group=="film":
        for arm in ("A13","B14","live"):launch(arm,"nw-40-film_10_1_3_1006")
        launch("liveX","cornerband-film_10_1_3_1006")
    else:raise ValueError(group)
if __name__=="__main__":
    for group in sys.argv[1:]:
        print("BEGIN",group,flush=True);run(group);print("DONE",group,flush=True)

