"""Identify the required split at an original ray, the optical page and the submitted spacing."""
from collections import Counter
import math
from lab13 import *
from metrics7 import bank
from quality7 import q

def trace(arm,name):
    folder=RESULTS/arm/name
    _,_,rows=read(folder)
    sim=q.host(lab.SRC,lab.HOST);slots={};evicted={};issued={};arrived={};frames=[]
    wanted={49,95,215,395,485,755,845,999}
    for r in rows:
        k=r["k"]
        if r["start"]!=NONE:issued[r["start"]]=k
        if r["done"]!=NONE:
            if r["evicted"]!=NONE:evicted[r["evicted"]]=k
            slots[r["slot"]]=r["done"];arrived[r["done"]]=k
        if k not in wanted:continue
        sim.media.cache={q.triple(v) for v in slots.values()}
        q.rebuild(sim,r,None)
        pose=tuple(r[j] for j in "x z eye h yaw pitch vx vz".split())+("",)
        _,_,im=sim.obs.assess(sim.draw,pose,4096,sim.domain,sim.media.cache,48)
        bins=np.array(q.CFG["visible"]["maxStepByDistance"]);dist=im["reference"]
        limit=bins[np.searchsorted(bins[:,0],dist),1]
        geom=im["hit"]&(abs(im["step"])<=limit)&(im["step"]!=0)&im["available"]&im["shown"]&(im["vertical"]<=np.maximum(.25,.008*dist))
        plan=set(map(int,r["plan"][:,0]));active=dict(r["active"].tolist());requested=set(map(int,r["want"]))
        resident=set(slots.values());aggregate=Counter();examples={}
        for iy,ix in zip(*np.where(im["hit"]&~geom)):
            x,z=np.clip(sim.obs.last[0][iy,ix,4:6].astype("i4"),0,32767).tolist()
            level=min(6,int(math.log2(limit[iy,ix]))-1)
            nodes=[((l+2)<<24)|((x>>(l+4))<<12)|(z>>(l+4)) for l in range(level+1)]
            pages=[bank(v) for v in nodes]
            selected=[u for u in nodes if u in plan];published=[u for u in nodes if u in active]
            if limit[iy,ix]>=256:state="baseResident"
            elif not any(p in resident for p in pages):
                state="reading" if r["busy"] in pages else "queued" if requested.intersection(pages) else "outsideDemand"
            elif not selected:state="sourceResidentNoSplit"
            elif not published:state="selectedNotPublished"
            elif all(active[u]<16 for u in published):state="transition"
            elif r["pressure"]:state="publishedWithBudgetCut"
            else:state="geometryOrSpacing"
            aggregate[state]+=1
            if state not in examples:
                examples[state]=dict(ray=[int(ix),int(iy)],metres=[x,z],allow=int(limit[iy,ix]),shownStep=float(im["step"][iy,ix]),
                    node=nodes,source=pages,planned=selected,published=[[v,active[v]] for v in published],queued=sorted(requested.intersection(pages)),
                    busy=r["busy"],resident=sorted(resident.intersection(pages)),lastIssue=[issued.get(p) for p in pages],
                    lastInstall=[arrived.get(p) for p in pages],lastEviction=[evicted.get(p) for p in pages])
        frames.append(dict(k=k,hits=int(im["hit"].sum()),correct=int(geom.sum()),states=dict(aggregate),examples=examples))
    save(RESULTS/"ray-sources"/arm/(name+".json"),frames)
if __name__=="__main__":trace(*sys.argv[1:3])

