"""Retain ordered frame populations, unclipped EE time, GS context and exact denominators."""
from collections import Counter
import itertools
from lab14 import *

STATES=("clear","enter","sustained","exit")
PHASES=("control","choose","io","publish","bake","pack","contact","begin","uv","send","drain","finish","align")
POSE=("px","pz","yaw","pitch","h")

def stats(rows,field,limit):
    if not rows:return dict(n=0)
    a=np.asarray([r[field]/MS for r in rows])
    bad=a>limit
    runs=[];last=-2;length=0
    for r,over in zip(rows,bad):
        length=(length+1 if r["k"]==last+1 else 1) if over else 0
        if over:runs.append(length)
        last=r["k"]
    return dict(n=len(a),mean=float(a.mean()),median=float(np.median(a)),p95=float(np.percentile(a,95)),
                p99=float(np.percentile(a,99)),peak=float(a.max()),over=int(bad.sum()),share=float(bad.mean()),
                streak=max(runs,default=0),lost=sum(max(0,round(r["interval"]/MS/GAME)-1) for r in rows if r["k"]))

def populations(rows,prep):
    given=rows[prep:]
    visible=[r for r in given if not r["screen"]&1]
    return {"preparation":rows[:prep],"panel":[r for r in given if r["screen"]&1],"moving":[r for r in visible if r["moved"]],
            "stationary":[r for r in visible if not r["moved"]],"visible":visible,"series":given}

def reduce(arm,label):
    path=RESULTS/arm/label
    meta,_,rows=read(path)
    if not rows:return {}
    previous=False
    for r in rows:
        cur=bool(r["pressure"])
        r["state"]=("sustained" if previous else "enter") if cur else ("exit" if previous else "clear")
        previous=cur
    sets=populations(rows,meta["prepare"])
    limit=GAME if int(load(path/"run.json")["config"].split()[7]) else 10.
    summary={}
    for name,g in {**sets,**{s:[r for r in sets["visible"] if r["state"]==s] for s in STATES}}.items():
        summary[name]=dict(service=stats(g,"service",limit),pack=stats(g,"pack",limit),meanPhasesMs={
            k:sum(r[k] for r in g)/(MS*len(g)) for k in PHASES} if g else {},
            work={k:round(sum(r[k] for r in g)/len(g),3) for k in ("tri","n","floor","kept","terrainBags","attempts","tiles")} if g else {})
    brief=("k","px","pz","x","z","eye","h","yaw","pitch","state","n","tri","kept","floor","legs","resident","done","start","screen")
    def context(r):
        return {k:r[k] for k in brief}|{k:round(r[k]/MS,5) for k in ("service","align","pack","interval","io","bake")}
    inc=[]
    for i,r in enumerate(rows):
        if r["service"]/MS>limit or r["align"]/MS>2 or (i and r["interval"]/MS>1.5*GAME):
            inc.append(dict(k=i,section="preparation" if i<meta["prepare"] else "panel" if r["screen"]&1 else "visible",
                            frames=[context(x) for x in rows[max(0,i-1):i+2]]))
    import gzip,json
    out=RESULTS/"contexts14"/arm/(label+".json.gz");out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(gzip.compress(json.dumps(inc,separators=(",",":")).encode(),mtime=0))
    shown=sets["visible"];tail=rows[-1]
    rec=dict(arm=arm,label=label,source=digest(path/"H6.bin.gz"),limit=limit,groups=summary,incidents=len(inc),
             vram=max(r["bytesGS"] for r in rows),nodes=max(r["n"] for r in rows),tri=max(r["tri"] for r in rows),
             pages=max(r["resident"] for r in rows),metres=sum(r["moved"] for r in shown),asked=sum(r["asked"] for r in shown),
             rejected=sum(r["asked"]>0 and not r["moved"] for r in shown),terminal=[tail["missing"],tail["busy"]],
             panelSteps=[r["k"] for r in sets["panel"]])
    save(RESULTS/"timing14"/arm/(label+".json"),rec)
    return rec

if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,*labels=job.split(":")
        if not labels:labels=[p.parent.name for p in (RESULTS/arm).glob("*/H6.bin.gz")]
        for label in labels:
            rec=reduce(arm,label)
            if rec:
                v=rec["groups"]["visible"]["service"];s=rec["groups"]["sustained"]
                print(arm,label,v["n"],round(v["p95"],3),v["over"],v["streak"],"sustained",s["service"].get("over"),s["pack"].get("mean"),flush=True)

