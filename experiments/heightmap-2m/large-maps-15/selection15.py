"""Explain the failed frames using the recorded ordered target, published nodes, weights and page cache."""
from collections import Counter
import gzip
import json
from lab15 import *
from metrics7 import bank

def run(final=False):
    data={}
    pairs=(("A14x","interiorband-q1_10_1_3"),("selectorB","interiorband-selection_10_1_3"),("bx15","interiorband-q1_10_1_3")) if final else (("A14x","interiorband-pre_10_1_3"),("pick55","interiorband-tune_10_1_3"),("bx15","interiorband-q1_10_1_3"))
    for arm,l in pairs:
        _,_,rows=read(RESULTS/arm/l)
        scores={r["k"]:r for r in json.loads(gzip.decompress((RESULTS/"rays"/arm/(l+".json.gz")).read_bytes()))}
        slots={};out=[]
        for r in rows:
            if r["done"]!=NONE:slots[r["slot"]]=r["done"]
            active={int(key):int(q) for key,q in r["active"]};plan=set(map(int,r["plan"][:,0]))
            if r["k"] not in range(160,206):continue
            add=plan-active.keys();retire=active.keys()-plan;cache=set(slots.values());ray=scores[r["k"]]
            out.append(dict(k=r["k"],h=r["h"],pitch=r["pitch"],distance=r["moved"],tri=r["tri"],pressure=r["pressure"],target=len(plan),
                active=len(active),prepared=r["new"],resident=len(cache),missing=r["missing"],busy=r["busy"],pendingTargets=sorted(add),
                waitingByLevel=dict(Counter(k>>24 for k in add)),retiring=[(k,active[k]) for k in sorted(retire)],
                waitingWithData=sum(bank(k) in cache for k in add),fullActive=sum(q==16 for q in active.values()),ray=ray))
        data[arm]=out
    save(RESULTS/"selection15.json",data)
if __name__=="__main__":run("final" in sys.argv)
