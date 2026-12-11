"""Compare moving surface projection on common actual camera updates, then resample the largest differences."""
from concurrent.futures import ProcessPoolExecutor
import time
from lab15 import *
from motion_dense15 import evaluate

def cached(a,l,mode,steps=None):
    f=RESULTS/("motion-"+mode+"15")/a/(l+".json")
    return load(f) if f.exists() else evaluate(a,l,mode,steps)

def pair(site):
    arms=("A14x" if site in prior.CASES or site=="interiorband" else "ax15","bx15")
    l=site+"-q1_10_1_3";out={}
    waits=time.monotonic()
    while not all((RESULTS/a/l/"host.json").exists() for a in arms):
        if time.monotonic()-waits>3600:raise RuntimeError("trace missing "+l)
        time.sleep(3)
    records={a:read(RESULTS/a/l)[2] for a in arms}
    wide=[{r["k"]:r for r in cached(a,l,"wide")} for a in arms]
    def pose(r):
        return tuple(round(r[x],4) for x in ("x","z","eye","h","yaw","pitch","px","pz","moved"))
    left={}
    for k in wide[0]:
        left.setdefault((pose(records[arms[0]][k-1]),pose(records[arms[0]][k])),[]).append(k)
    compared=[]
    for k,y in wide[1].items():
        choices=left.get((pose(records[arms[1]][k-1]),pose(records[arms[1]][k])),[])
        if choices:
            j=min(choices,key=lambda j:abs(j-k))
            x=wide[0][j]
            compared.append(dict(kA=j,kB=k,maxA=x["maxPixels"],maxB=y["maxPixels"],delta=y["maxPixels"]-x["maxPixels"]))
    largest=sorted(compared,key=lambda r:r["delta"],reverse=True)[:5]
    bysize=sorted(compared,key=lambda r:max(r["maxA"],r["maxB"]),reverse=True)[:5]
    for i,a in enumerate(arms):
        keys={r["kA" if i==0 else "kB"]+d for r in largest+bysize for d in (-1,0,1)}
        if site=="interiorband":keys.update(range(134,157));keys.update(range(169,201))
        full=cached(a,l,"paired",keys)
        def aggregate(seq):
            return dict(frames=len(seq),rays=sum(r["n"] for r in seq),over1=sum(r["overPixel"] for r in seq),
                        over2=sum(r["over2px"] for r in seq),worst=max(seq,key=lambda r:r["maxPixels"]) if seq else None)
        out[a]=dict(wide=aggregate(list(wide[i].values())),dense=aggregate(full))
    save(RESULTS/"paired-motion15"/(site+".json"),dict(arms=arms,matched=len(compared),largest=largest,largestEither=bysize,runs=out))
    return site

if __name__=="__main__":
    with ProcessPoolExecutor(3) as pool:
        for site in pool.map(pair,("interiorband","reverseband","sideband","cornerband","approach","turncut","inlandarc","highorbit","highbank")):print(site,flush=True)
