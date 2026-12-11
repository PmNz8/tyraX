"""Distinguish normal admission, deliberate relocation, cap recovery and optical cancellation."""
from lab15 import *
from collections import Counter

def run():
    data={}
    for arm in ("A14","B15"):
        for l in ("start-entry_10_1_3","relocate_10_1_3","revisit_10_1_3","pressure_10_1_0","reserve_10_0_0","fault_10_1_3","pad_10_1_3","blind-q1_10_1_3","pivot-q1_10_1_3","border-q1_10_1_3"):
            m,_,rows=read(RESULTS/arm/l)
            entry=load(RESULTS/"quality13"/arm/(l+".json"))["entry"]
            trail=load(RESULTS/"stream13"/arm/(l+".json"))
            steps=[]
            for j,r in enumerate(rows):
                prev=rows[j-1] if j else None
                if not j or r["jump"] or (prev and (r["cap"]!=prev["cap"] or bool(r["screen"]&1)!=bool(prev["screen"]&1))) or r["cancel"] or r["late"] or r["invalid"]:
                    steps.append({k:r[k] for k in ("k","jump","screen","reason","x","z","px","pz","busy","done","start","missing","cancel","late","invalid","cap","tri","pressure","resident","asked","moved")}|
                        dict(previousRead=prev["busy"] if prev else NONE,previousCap=prev["cap"] if prev else None))
            visible=[r for r in rows[m["prepare"]:] if not r["screen"]&1];limits=sorted({r["cap"] for r in rows})
            data[arm+"/"+l]=dict(updates=len(rows),prepared=m["prepare"],visible=len(visible),denied=sum(r["asked"]>0 and not r["moved"] for r in visible),
               metres=sum(r["moved"] for r in visible),entry=entry,events=steps,caps=limits,io=trail["stats"],terminal=trail["terminal"],
               mainFirstFlipMs=rows[0]["firstFlip"]/MS,capViolation=sum(r["tri"]>r["cap"] for r in rows))
    save(RESULTS/"state15.json",data)
if __name__=="__main__":run()
