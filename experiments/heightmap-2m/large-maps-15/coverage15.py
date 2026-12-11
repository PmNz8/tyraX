"""Add whole launches including preparation and compare dense movement, supply and resource peaks."""
from lab15 import *
import timing14

def whole():
    for path in (RESULTS/"timing14").glob("*/*.json"):
        timing=load(path);groups=timing["groups"]
        if "wholeRun" in groups:continue
        if not groups["preparation"]["service"]["n"]:groups["wholeRun"]=groups["series"]
        else:
            _,_,rows=read(RESULTS/path.parent.name/path.stem)
            groups["wholeRun"]=dict(service=timing14.stats(rows,"service",timing["limit"]),
                                    pack=timing14.stats(rows,"pack",timing["limit"]))
        save(path,timing)

def compare():
    import state15
    state15.run()
    out={};mem=load(RESULTS/"memory15.json");supply=load(RESULTS/"supply15.json")
    for a,b in (("minA","minB"),("bareAI","bareB"),("minAX","minBX"),("bareAX","bareBX")):
        rr={};m,n=(mem[v]["runs"] for v in (a,b))
        for l in m.keys()&n.keys():
            rr[l]={key:[m[l][key],n[l][key],n[l][key]-m[l][key]] for key in ("process","heap","joinedPeak","coexistPeak","terrain") if key in n[l]}
        out[a+"/"+b]=rr
    flights={}
    for s in CASES:
        l=s+"-q1_10_1_3";arms=("A14x" if s in prior.CASES or s=="interiorband" else "ax15","bx15")
        rec={}
        for a in arms:
            m,_,rows=read(RESULTS/a/l);g=[r for r in rows[m["prepare"]:] if not r["screen"]&1]
            prev=None;ch=[];refresh=[]
            for r in g:
                keys=set(map(int,r["plan"][:,0]))
                if prev is not None:ch.append(len(keys^prev))
                prev=keys
                if r["new"]:refresh.append(r["k"])
            rec[a]=dict(updates=len(g),planChanges=sum(bool(x) for x in ch),meanDifference=float(np.mean(ch)),maxDifference=max(ch),
                submittedTriangles=[min(r["tri"] for r in g),float(np.mean([r["tri"] for r in g])),max(r["tri"] for r in g)],
                packages=[min(r["terrainBags"] for r in g),float(np.mean([r["terrainBags"] for r in g])),max(r["terrainBags"] for r in g)],
                active=[min(r["n"] for r in g),max(r["n"] for r in g)],publications=len(refresh),cameraRaises=sum(r["cameraRaise"]>.001 for r in g),
                chooseMs=float(np.mean([r["choose"]/MS for r in g])),packMs=float(np.mean([r["pack"]/MS for r in g])),
                supply=supply[a+"/"+l], DVD=load(RESULTS/"stream13"/a/(l+".json"))["bytesIssued"])
        flights[s]=rec
    historical=load(PARENT/"results/pooled14.json")
    historical={k:v for k,v in historical.items() if "/speed" in k}
    save(RESULTS/"comparison15.json",dict(memoryDeltas=out,high=flights,historicalB13=historical))

if __name__=="__main__":
    for job in sys.argv[1:]:{"whole":whole,"compare":compare}[job]()
