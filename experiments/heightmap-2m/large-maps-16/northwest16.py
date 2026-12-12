"""Recheck the inherited 10 ms pressure exception on both exact and scene-off builds."""
from media16 import *
from rollup16 import BANDS,series
from collections import defaultdict


def evaluate():
    records=[];matched=[]
    for speed in (20,40):
        levels=defaultdict(list)
        for rep in (1,2):
            label=f"nw-{speed}-q{rep}_10_1_0"
            pairs={}
            for arm in ("terrainB","C16"):
                m,_,rows=read(RESULTS/arm/label)
                if arm=="C16":companion(RESULTS/arm/label,rows)
                assert all(not(r["actors"] or r["decor"] or r["submitted"]) for r in rows)
                last=False;pairs[arm]=[]
                for r in rows:
                    current=bool(r["pressure"])
                    state=("sustained" if last else "enter") if current else ("exit" if last else "clear")
                    last=current
                    if r["k"]<m["prepare"] or r["screen"]&1:continue
                    pairs[arm].append(r)
                    for category in ("total",state):
                        levels[arm,category].append(r)
            old,new=pairs["terrainB"],pairs["C16"]
            sameInputs=[(a,b) for a,b in zip(old,new) if same(a,b) and a["pressure"]==b["pressure"]]
            def outside(q):return q["service"]>MS*10
            matched.append(dict(speed=speed,rep=rep,controlN=len(old),candidateN=len(new),
                matched=len(sameInputs),bothOver=sum(outside(a) and outside(b) for a,b in sameInputs),
                onlyB=sum(outside(a) and not outside(b) for a,b in sameInputs),
                onlyC=sum(outside(b) and not outside(a) for a,b in sameInputs),
                matchedDelta=dist([(b["service"]-a["service"])/MS for a,b in sameInputs]) if sameInputs else {}))
        for (arm,category),samples in levels.items():
            keys=["service","choose","pack","publish","align","send","io","tri"]
            disto=distribution(samples,keys)
            records.append(dict(speed=speed,arm=arm,state=category,
                **{k:disto[k] for k in ("n","over10","late","lost")},
                **{k+"_"+s:disto[k][s] for k in keys for s in BANDS}))
    save_json(RESULTS/"nwPairs16.json",matched)
    series(RESULTS/"nw16.csv",records)
    for r in records:
        if r["state"]!="total":continue
        print(r["speed"],r["arm"],r["n"],r["over10"],r["late"],r["lost"],r["service_mean"],flush=True)


if __name__=="__main__":evaluate()
