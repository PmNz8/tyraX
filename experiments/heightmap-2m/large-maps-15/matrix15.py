"""Run one emulated optical drive at a time; each run starts a fresh process."""
import os
import sys
from lab15 import *
import timing14

def pair(label,a,b,reverse=False):
    for arm in ((b,a) if reverse else (a,b)):launch(arm,label)

def hardest():
    metrics={"side":[],"corner":[]}
    for i,site in enumerate(base.sites[:8]):
        name=f"{site['name']}-{site['speed']}"
        label=name+"-q1_10_1_3"
        row=timing14.reduce("B15",label)["groups"]["visible"]["service"]
        metrics["side" if i<4 else "corner"].append(dict(name=name,p95=row["p95"],mean=row["mean"]))
    answer=[max(rows,key=lambda r:(r["p95"],r["mean"]))["name"] for rows in metrics.values()]
    save(RESULTS/"hardest15.json",dict(selected=answer,metrics=metrics))
    return answer

def run(group):
    if group=="nw":
        for rep in (1,2):
            for v in ((20,40) if rep==1 else (40,20)):
                pair(f"nw-{v}-q{rep}_10_1_0","terrainA","terrainB",(rep==2)^(v==40))
    if group=="short":
        for parts,a,b in ((0,"terrainA","terrainB"),(3,"A14","B15")):
            for rep in (1,2):
                for v in ((20,40) if rep==1 else (40,20)):
                    pair(f"speed{v}-q{rep}_10_1_{parts}",a,b,(rep==2)^(v==40))
    if group=="high":
        for i,name in enumerate(("interiorband","reverseband","sideband","cornerband","approach","turncut","inlandarc","highorbit","highbank")):
            a="A14x" if name in prior.CASES or name=="interiorband" else "ax15"
            pair(name+"-q1_10_1_3",a,"bx15",i%2)
    if group=="edges":
        for i,s in enumerate(base.sites[:8]):
            pair(f"{s['name']}-{s['speed']}-q1_10_1_3","A14","B15",i%2)
        for i,name in enumerate(hardest()):pair(name+"-q2_10_1_3","A14","B15",i==0)
    if group=="state":
        for i,label in enumerate(("border-q1_10_1_3","relocate_10_1_3","revisit_10_1_3","pressure_10_1_0","fault_10_1_3",
                              "pad_10_1_3","reserve_10_0_0","pivot-q1_10_1_3","slope-q1_10_1_3","ridge-q1_10_1_3","blind-q1_10_1_3")):
            pair(label,"A14","B15",i%2)
    if group=="long":
        for v in (20,40):pair(f"long{v}-q1_10_1_3","tripA","tripB",v==40)
        pair("long40-east_10_1_3","returnA","returnB")
    if group=="proof":
        for i,name in enumerate(("nw-40","pressure","border","pad","relocate","interiorband","reverseband","highorbit","cornerband","highbank")):
            label=name+"-w_10_1_"+("0" if name=="pressure" else "3")
            if name in CASES:pair(label,"proofAX","proofBX",i%2)
            else:pair(label,"proofA","proofB",i%2)
    if group=="memory":
        sites=load(RESULTS/"hardest15.json")["selected"]
        for parts,a,b,ax,bx in ((3,"minA","minB","minAX","minBX"),(0,"bareAI","bareB","bareAX","bareBX")):
            for i,name in enumerate(("start","relocate","pressure",*sites,"long40","interiorband","highorbit","highbank")):
                pair(f"{name}-mem_10_1_{parts}",ax if name in CASES else a,bx if name in CASES else b,i%2)
    if group=="gs":
        ref=Path(os.environ["H2ISO"])
        discs=(ref,WORK/"candidate.iso")
        for rep in (1,2):
            seq=[("gsHostA",0),("gsHostB",1),("gsHostB",0),("gsHostA",1)]
            for arm,idx in (seq if rep==1 else reversed(seq)):
                base.old.MEDIA=discs[idx]
                launch(arm,f"nw-40-d{idx}-r{rep}_10_1_3")
        base.old.MEDIA=ref
        pair("speed40-overhead_10_1_3","A14","gsHostA")
        pair("speed40-overhead_10_1_3","B15","gsHostB",True)
    if group=="film":
        for arm in ("filmA","filmB"):launch(arm,"nw-40-film_10_1_3_1006")
        for arm in ("filmAX","filmBX"):launch(arm,"cornerband-film_10_1_3_1006")
if __name__=="__main__":
    for group in sys.argv[1:]:
        print("Starting",group,flush=True);run(group)
