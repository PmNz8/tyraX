"""Match a primary timing outlier by leg and physical position rather than only by frame number."""
from lab12 import *
import math,re
from functools import lru_cache

@lru_cache(maxsize=3)
def controlled(arm,name):
    m,_,rows=read(RESULTS/arm/name)
    return rows[m["prepare"]:]
def point(r):
    keys="i k px pz trip legs tri actors decor submitted materials inflight issued terrainBags objectBags busy start done evicted cancel late new resident count n asked moved".split()
    out={k:r[k] for k in keys}
    out["ms"]={k:r[k]/MS for k in "service end interval align drain choose publish pack send modelSend actorTicks objectTicks control".split()}
    return out

def matching():
    out=[]
    for arm in ["A","B"]:
        for folder in sorted((RESULTS/arm).iterdir()):
            name=folder.name
            if not re.fullmatch(r"(speed|long)(20|40)-[123]_10_1_3",name):continue
            g=controlled(arm,name)
            for k,r in enumerate(g):
                if r["service"]<=GAME*MS and r["interval"]<=1.5*GAME*MS and r["align"]<2*MS:continue
                peers=[]
                for other in ["A","B"]:
                    for label in sorted((RESULTS/other).glob(name.split("-")[0]+"-?_10_1_3")):
                        if other==arm and label.name==name:continue
                        candidate=controlled(other,label.name)
                        # Positions during a turn can repeat. The camera yaw separates them.
                        s=min((x for x in candidate if x["legs"]==r["legs"]),key=lambda x:(
                            (x["px"]-r["px"])**2+(x["pz"]-r["pz"])**2+.0001*(x["yaw"]-r["yaw"])**2,abs(x["i"]-r["i"])))
                        peers.append(dict(arm=other,name=label.name,distance=math.hypot(s["px"]-r["px"],s["pz"]-r["pz"]),
                            yawDelta=abs(s["yaw"]-r["yaw"]),row=point(s)))
                out.append(dict(arm=arm,name=name,step=r["i"],actual=[point(x) for x in g[max(0,k-3):k+4]],peers=peers))
    save(RESULTS/"matched-incidents.json",out)
if __name__=="__main__":matching()
