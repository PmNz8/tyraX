"""Fine-ray windows, full-pose comparisons, diagnostic phases and inclusive paired service."""
import gzip
import json
import math
import sys
from collections import Counter
from functools import lru_cache
from lab15 import *
import compare14
import timing14
import observe13
from quality7 import q

def fine(arm,label):
    from metrics7 import bank
    _,_,rows=read(RESULTS/arm/label);sim=q.host(base.lab.SRC,base.lab.HOST)
    sim.obs.reference=lru_cache(maxsize=10)(sim.obs.reference)
    original=label.startswith("interiorband")
    wanted=set(range(167,203)) if original else set()
    meta,_,_=read(RESULTS/arm/label)
    reveal=next((r["k"] for r in rows if not r["screen"]&1),0)
    allr=json.loads(gzip.decompress((RESULTS/"rays"/arm/(label+".json.gz")).read_bytes()))
    shown=[r for r in allr if not r["panel"] and r["hits"]]
    if shown:
        lowest=min(shown,key=lambda x:x["good"]/x["hits"])["k"]
        wanted.update(range(lowest-2,lowest+3))
    for k in (reveal,reveal+1,reveal+30,len(rows)-1):wanted.add(k)
    for i,r in enumerate(rows):
        if i and r["legs"]!=rows[i-1]["legs"]:wanted.update((i-1,i,i+1))
    slots={};out=[]
    for r in rows:
        if r["done"]!=NONE:slots[r["slot"]]=q.triple(r["done"])
        if r["k"] not in wanted or "active" not in r:continue
        sim.media.cache=set(slots.values());rec=q.rebuild(sim,r,None)
        hi=observe13.score(sim,r,144,True);out.append(dict(k=r["k"],moved=r["moved"],panel=r["screen"]&1,
            tri=r["tri"],n=r["n"],target=r["count"],pressure=r["pressure"],resident=r["resident"],pending=r["busy"],**hi))
    save(RESULTS/"dense15"/arm/(label+".json"),out)

def slow():
    from screen15 import library
    import screen13
    from routes import ground
    sim=q.host(base.lab.SRC,base.lab.HOST);lib=library(FINAL_SELECTOR,True);records=[]
    for band,d in ((52,1),(52,-1),(56,1),(56,-1)):
        lib.resetSweep(9)
        for degrees in (np.linspace(14,32,73) if d==1 else np.linspace(32,14,73)):
            yaw=float(degrees);pitch=band+(yaw-14)*.35;h=78+(yaw-14)*.22
            x=17632.+.25*math.sin(math.radians(yaw));z=14172.
            plan=np.empty((192,2),"<u4");state=np.empty(8,"i4")
            n=lib.sweep(x,z,h,yaw,pitch,plan.ctypes.data,state.ctypes.data)
            boom=9.6*math.cos(math.radians(pitch));cx=x-boom*math.cos(math.radians(yaw));cz=z-boom*math.sin(math.radians(yaw))
            pose=dict(x=cx,z=cz,h=h,eye=max(ground(sim.obs.src,x,z)+h+9.6*math.sin(math.radians(pitch))+1.04,ground(sim.obs.src,cx,cz)+.4),
                px=x,pz=z,nx=x,nz=z,yaw=yaw,pitch=pitch,vx=0,vz=0)
            records.append(dict(direction=d,pose=pose,state=state.tolist(),**screen13.assessment(sim,pose,plan[:n])))
    save(RESULTS/"slowturn15.json",records)

def side():
    import extra14,motion12,dragon14
    fixed=PARENT/"results/fixed-input14.json"
    assert digest(fixed)==digest(OLD/"results/fixed-input14.json")
    (RESULTS/"fixed-input14.json").write_bytes(fixed.read_bytes())
    for arm in ("A14","B15"):
        extra14.original(arm)
        for case in ("pad_10_1_3","slope-q1_10_1_3","ridge-q1_10_1_3","pivot-q1_10_1_3","nw-40-q1_10_1_3"):
            summary=RESULTS/"dragon14"/arm/(case+".json")
            if not (summary.exists() and summary.with_suffix(".json.gz").exists()):
                dragon14.inspect(arm,case)
    for arm in ("A14","B15"):
        if not (RESULTS/"motion"/arm/"nw-40-q1_10_1_3.json").exists():motion12.test(arm,"nw-40-q1_10_1_3")

def high():
    import motion12
    for site in CASES:
        arms=("A14x" if site in prior.CASES or site=="interiorband" else "ax15","bx15")
        for arm in arms:
            label=site+"-q1_10_1_3";fine(arm,label)
            motion12.test(arm,label)

def prof():
    out={}
    for arm in ("profA","profB"):
        m,_,rows=read(RESULTS/arm/"nw-40-profile_10_1_0")
        previous=False
        for r in rows:
            cur=bool(r["pressure"]);r["state"]=("sustained" if previous else "enter") if cur else ("exit" if previous else "clear");previous=cur
        v=[r for r in rows[m["prepare"]:] if not r["screen"]&1]
        fields={"orderMs":"cells","indexMs":"attempts","emitMs":"grids","ranges":"changed","leaves":"edges","passes":"vertices",
                "linkMs":"live","envelopes":"free","certHits":"arena","certTests":"wait","classifications":"unknown"}
        out[arm]={}
        for state in timing14.STATES:
            g=[r for r in v if r["state"]==state]
            out[arm][state]={"n":len(g)}|{k:float(np.mean([r[f] for r in g]))/(MS if k.endswith("Ms") else 1) for k,f in fields.items()} if g else {"n":0}
    save(RESULTS/"profile15.json",out)
def aligned():
    screening=load(RESULTS/"screening15/matched15.json")
    out={k:v for k,v in screening.items() if k.split("/")[0] in ("costT","earlyT","fastT")}
    out["selectorFlat"]=screening["selector"]
    out["routeOverhead"]=screening["routeOverhead"]
    for parts,a,b in ((0,"terrainA","terrainB"),(3,"A14","B15")):
        for path in (RESULTS/b).glob("*/summary.json"):
            l=path.parent.name
            if (RESULTS/a/l/"H6.bin.gz").exists() and "-film_" not in l:out[b+"/"+l]=compare14.aligned(a,b,l)
    out["selector"]=compare14.aligned("A14x","selectorB","interiorband-q1_10_1_3","interiorband-selection_10_1_3")
    out["integration"]=compare14.aligned("A14x","bx15","interiorband-q1_10_1_3")
    for a in ("terrainA","terrainB"):
        for v in (20,40):out[f"repeat/{a}/{v}"]=compare14.repeated(a,v)
    save(RESULTS/"matched15.json",out)
if __name__=="__main__":
    for job in sys.argv[1:]:{"slow":slow,"side":side,"high":high,"profile":prof,"matched":aligned}[job]()
