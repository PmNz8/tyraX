"""Join the final qualification without combining the separate spatial, timing and input gates."""
import gzip
import json
from collections import Counter
from lab15 import *
import decision14
import timing14

def control():
    data=load(RESULTS/"controller15.json");counts={};mismatch=[];admission=[];focus=Counter()
    for i,r in enumerate(data["samples"]):
        k=r["k"];ph=r["phase"];g=counts.setdefault(ph,dict(samples=0,accepted=0,stopped=0,held=0,rawMatch=0,first=r,last=r))
        g["samples"]+=1;g["accepted"]+=r["moved"]>0;g["stopped"]+=r["moved"]==0;g["last"]=r
        if r["window"]:focus[(r["window"]["target"]==r["window"]["focus"],r["window"]["target"]==r["window"]["foreground"])]+=1
        if i<2 or data["samples"][i-2]["intended"]!=r["intended"] or not r["ok"] or r["panel"]:continue
        axis=r["axes"];keys=set(r["intended"]);req=[v for v in ("W","A","S","D") if v in keys]
        if len(req)!=1:continue
        good={"W":axis[1]<104,"A":axis[0]<104,"S":axis[1]>152,"D":axis[0]>152}[req[0]]
        g["held"]+=1;g["rawMatch"]+=good
        if not good:mismatch.append(dict(k=k,phase=ph,expected=req[0],axes=axis,asked=r["asked"],moved=r["moved"],panel=r["panel"],window=r["window"]))
        if good and not r["moved"]:admission.append(dict(k=k,reason=r["reason"],asked=r["asked"],phase=ph,io=r["busy"],panel=r["panel"]))
    result=dict(complete=data["complete"],profile=data["profile"],disc=data["disc"],elf=data["elf"],samples=len(data["samples"]),
                edges=len(data["allEdges"]),groups=counts,stalls=data["stalls"],rawMismatches=mismatch,padPresent=sum(r["ok"] for r in data["samples"]),
                admission=admission,focusStates={str(k):v for k,v in focus.items()},walkFly=sorted({r["fly"] for r in data["samples"]}),
                maxX=max(r["pos"][0] for r in data["samples"]),minZ=min(r["pos"][1] for r in data["samples"]))
    save(RESULTS/"controller-summary15.json",result);return result

def scene():
    data={}
    for arm in ("A14","B15","A14x","ax15","bx15","tripA","tripB","returnA","returnB","gsHostB"):
        for p in (RESULTS/arm).glob("*/summary.json"):
            if not (p.parent/"H6.bin.gz").exists():continue
            label=p.parent.name
            if "-film_" in label:continue
            cfg=load(p.parent/"run.json")["config"].split()
            if int(cfg[7])!=3:continue
            m,_,rs=read(p.parent);g=[r for r in rs[m["prepare"]:] if not r["screen"]&1]
            if not g:continue
            has=[r for r in g if r["submitted"]]
            data[arm+"/"+label]=dict(frames=len(g),actor=[min(r["actors"] for r in g),max(r["actors"] for r in g)],clips=sorted({r["clip"] for r in g}),
               props=max(r["submitted"] for r in g),farthest=max((r["farthest"] for r in has),default=0),tri=max(r["tri"] for r in g))
    save(RESULTS/"scene15.json",data)

def provenance():
    totals=Counter()
    for p in (RESULTS/"observer-reuse14").glob("*/*.json"):totals.update(load(p))
    qfiles=list((RESULTS/"quality13").glob("*/*.json"));witness=[load(p) for p in qfiles if p.parent.name in ("proofA","proofB","proofAX","proofBX","fastProof")]
    observers={}
    for name in ("qualify14.py","../large-maps-13/observe13.py","../large-maps-7/quality7.py","../large-maps-6/quality6.py","../large-maps-3/scenario.py"):
        f=PARENT/name
        if f.exists():observers[name]=digest(f)
    for name in ("resolve.dll","control/oracle.dll"):
        observers[name]=digest(Path(base.lab.HOST)/name)
    save(RESULTS/"observer-summary15.json",dict(activities=dict(totals),form=load(RESULTS/"observer-seed15.json"),code=observers,
         witnessTriangles=sum(r["witnessTriangles"] for r in witness),witnessRuns=len(witness),
         maxY=max(r["maxHeightWitness"] for r in witness),maxSeam=max(load(p)["maxSeam"] for p in qfiles),maxContact=max(load(p)["maxContact"] for p in qfiles)))

def run():
    ctrl=control();scene();provenance()
    qual=load(RESULTS/"qualification15.json");mem=load(RESULTS/"memory15.json");vram=load(RESULTS/"vram15.json")
    gs=load(RESULTS/"gs15.json");campaign=load(RESULTS/"campaign15.json")
    groups={}
    for arm in ("terrainA","terrainB"):
        for v in (20,40):
            rows=[load(RESULTS/"timing14"/arm/f"nw-{v}-q{r}_10_1_0.json") for r in (1,2)]
            out={}
            for s in ("visible","series",*timing14.STATES):
                xx=[r["groups"][s]["service"] for r in rows];n=sum(y["n"] for y in xx)
                out[s]=dict(n=n,mean=sum(y["n"]*y["mean"] for y in xx)/n,over=sum(y["over"] for y in xx),max=max(y["peak"] for y in xx))
            groups[f"{arm}/{v}"]=out
    dragons={};motion={}
    for a in ("A14","B15"):
        d=[load(p) for p in (RESULTS/"dragon14"/a).glob("*.json")]
        dragons[a]={}
        for key in ("walking","transition","flying","all"):
            v=[x[key] for x in d if key in x]
            if v:dragons[a][key]={k:sum(r[k] for r in v) for k in ("poses","vertices","below","belowZero","grounded","offscreen")}|{
                  "minClearance":min(r["minClearance"] for r in v),"worstFrame":max(r["worstFrame"] for r in v)}
    for arm in ("A14","A14x","ax15","B15","bx15"):
        vals=[g for p in (RESULTS/"motion"/arm).glob("*.json") for g in load(p)["groups"].values()]
        if vals:motion[arm]=dict(overPixel=sum(r["overPixel"] for r in vals),maxPixels=max(r["maxPixels"] for r in vals),samples=sum(r["n"] for r in vals))
    result=dict(quality=qual,terrainNW=groups,process=dict(A14=mem["minA"]["boundedProcess"],B15=mem["minB"]["boundedProcess"],cap=6340608),
         terrainRAM=dict(A14=mem["bareAI"]["boundedTerrain"],B15=mem["bareB"]["boundedTerrain"],cap=4499327),
         VRAM=vram["maximum"],maxNodes=max(r["nodes"] for r in campaign),maxTriangles=max(r["tri"] for r in campaign),
         maxPages=max(r["pages"] for r in campaign),dragons=dragons,motion=motion,controller={k:ctrl[k] for k in ("complete","samples","edges","stalls","maxX","minZ")},
         gs={key:dict(late=r["serviceLate"],waitOver2=r["finishOver2"],exposure=r["visible"],lost=r["split"]["service"]["lost"],maxAlign=r["split"]["align"]["peak"]) for key,r in gs["runs"].items()})
    save(RESULTS/"verdict15.json",result)
if __name__=="__main__":run()
