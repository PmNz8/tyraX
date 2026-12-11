"""Join the final qualification using explicit populations and independent quality, timing and contact statuses."""
from collections import Counter
import gzip
import json
from lab14 import *
import timing14
import resources14

def quality(arm,label):
    report=load(RESULTS/"quality13"/arm/(label+".json"))
    rows=json.loads(gzip.decompress((RESULTS/"rays"/arm/(label+".json.gz")).read_bytes()))
    shown=report["frames"]["shown"]
    prep=load(RESULTS/arm/label/"summary.json")["meta"]["prepare"]
    dist=[100*r["good"]/r["hits"] for r in rows if not r["panel"] and r["hits"] and r["k"]>=prep]
    return dict(**shown,geomPct=[float(np.percentile(dist,i)) for i in (0,1,5,50,95,100)] if dist else [],
        scoredCuts=report["observed"],updates=report["recorded"],M1=report["M1"]["shown"],
        last256=report["frames"]["last256"],entry=[{k:s[k] for k in ("start","ready","reveal","firstG95","accepted")} for s in report["entry"]],
        deep=len(report["deep"]),witness=report["witnessTriangles"],
        heightWitness=report["maxHeightWitness"],seam=report["maxSeam"],contact=report["maxContact"])
def combined(items):
    return {k:sum(r[k] for r in items) for k in ("passed","failed","na","hits","correct")} | {
        "worstPct":min((100*r["worst"][1]/r["worst"][2] for r in items if r["worst"]),default=None),
        "maxStreak":max(r["longest"] for r in items)}
def core():
    groups={}
    groups["edges"]=[(s["name"]+"-"+str(s["speed"])+"-q1_10_1_3","A13","B14") for s in base.sites[:8]]
    groups["new"]=[(name+"-q1_10_1_3","A13x","B14x") for name in CASES]
    groups["correctedNew"]=[(name+"-q1_10_1_3","interiorA" if name in EXTRA_CASES else "A13x","repairX") for name in CASES|EXTRA_CASES]
    groups["east"]=[("border-q1_10_1_3","A13","B14")]
    groups["nw"]=[(f"nw-{speed}-q{rep}_10_1_0","terrainA","terrainB") for speed in (20,40) for rep in (1,2)]
    groups["interior"]=[(f"speed{speed}-q{rep}_10_1_{parts}",a,b) for speed in (20,40) for parts,a,b,num in (
        (3,"A13","B14",3),(0,"terrainA","terrainB",2)) for rep in range(1,num+1)]
    groups["journeys"]=[(f"long{v}-q1_10_1_3","A13","B14") for v in (20,40)]+[("long40-east_10_1_3","eastReturnA","eastReturnB")]
    groups["state"]=[(l,"A13","B14") for l in ("relocate_10_1_3","revisit_10_1_3","pad_10_1_3","pivot-q1_10_1_3","slope-q1_10_1_3","ridge-q1_10_1_3","blind-q1_10_1_3","reserve_10_0_0")]
    groups["forced"]=[(l,"A13","B14") for l in ("pressure_10_1_0","fault_10_1_3")]
    groups["repeatedEdges"]=[(load(RESULTS/"hardest14.json")[g]["label"].replace("-q1_","-q2_"),"A13","B14") for g in ("side","corner")]
    rows={};sums={}
    for group,trials in groups.items():
        halves=[[],[]]
        for label,a,b in trials:
            for side,arm in enumerate((a,b)):
                q=quality(arm,label);halves[side].append(q)
                rows[arm+"/"+label]=q
        sums[group]=dict(A=combined(halves[0]),B=combined(halves[1]))
    live={p.name[:-5]:quality(p.parent.name,p.name[:-5]) for arm in ("finalLive","finalX") for p in (RESULTS/"quality13"/arm).glob("*.json")}
    witnesses={arm+"/"+p.stem:quality(arm,p.stem) for arm in ("witnessA","witnessB","witnessX","finalProof")
               for p in (RESULTS/"quality13"/arm).glob("*.json")}
    assert len(witnesses)>=11 and len(live)>=8
    save(RESULTS/"quality14.json",dict(groups=sums,byRun=rows,integrated=live,witnesses=witnesses))
    return groups,sums,live,witnesses

def profiles():
    resources14.operation_profiles()
    baseline=load(RESULTS/"profile14.json");_,_,rows=read(RESULTS/"profileB/nw-40-profile_10_1_0")
    previous=False;states={s:[] for s in timing14.STATES}
    for r in rows:
        cur=bool(r["pressure"]);s=("sustained" if previous else "enter") if cur else ("exit" if previous else "clear")
        if not r["screen"]&1:states[s].append(r)
        previous=cur
    other={}
    for state,g in states.items():
        out=dict(n=len(g))
        for field,k,div in (("orderMs","cells",MS),("indexMs","attempts",MS),("emissionMs","grids",MS),
                ("rangeVisits","changed",1),("leafVisits","edges",1),("packCalls","vertices",1),("linksMs","live",MS),
                ("newEnvelopes","free",1),("certificateHits","arena",1),("eligible","wait",1),("classifications","unknown",1)):
            out[field]=float(np.mean([r[k]/div for r in g]))
        out["linkRebuilds"]=sum(r["live"]>0 for r in g);out["peakLinkMs"]=max(r["live"]/MS for r in g)
        other[state]=out
    save(RESULTS/"profile-comparison14.json",dict(A=baseline,B=other,initialB={k:rows[0][k] for k in ("live","free","arena","changed","edges","vertices")}))

def verdict():
    groups,sums,live,wits=core();res=resources14.memory();vram=resources14.vram()
    repeats=load(RESULTS/"repeats14.json");times={}
    labels=[(a,label) for trials in groups.values() for label,a,b in trials]+[(b,label) for trials in groups.values() for label,a,b in trials]
    labels+= [(arm,p.stem) for arm in ("finalLive","finalX") for p in (RESULTS/"quality13"/arm).glob("*.json")]
    for arm,label in labels:
        key=arm+"/"+label
        t=load(RESULTS/"timing14"/arm/(label+".json"))
        times[key]=dict(service=t["groups"]["visible"]["service"],wholeSeries=t["groups"]["series"]["service"],held=t["rejected"],
            metres=t["metres"],asked=t["asked"],nodes=t["nodes"],tri=t["tri"],pages=t["pages"],gs=t["vram"],pending=t["terminal"])
    save(RESULTS/"timing-index14.json",times)
    dr={}
    for a in ("B14","A13","finalLive","B14x","finalX","repairX","interiorA"):
        for f in (RESULTS/"dragon14"/a).glob("*.json"):dr[a+"/"+f.stem]=load(f)
    normal=[(arm,label) for name,trials in groups.items() if name not in ("forced","state") for label,_,arm in trials]
    faults=[]
    caps=dict(process=res["finalPlay"]["boundedProcess"],terrain=res["finalBare"]["boundedTerrain"],vram=vram["maximum"])
    for k,lim in dict(process=6340608,terrain=4499327,vram=2998272).items():
        if caps[k]>lim:faults.append(k+" exceeds ceiling")
    for a,l in normal:
        entry=times[a+"/"+l]
        if entry["nodes"]>192 or entry["tri"]>7168 or entry["pages"]>51:faults.append("geometry or slot ceiling")
    travel=load(RESULTS/"travel14.json")
    newHolds=[key for key,vals in travel["comparisons"].items() if not vals["forced"] and
              (vals["finalMovingHolds"]>vals["controlMovingHolds"] or vals["finalFirstHolds"]>vals["controlFirstHolds"])]
    qualityProblems=[k for k in ("edges","correctedNew","east","nw","interior","repeatedEdges") if sums[k]["B"]["failed"]]
    regression=[k for k in qualityProblems if sums[k]["B"]["failed"]>sums[k]["A"]["failed"]]
    for q in wits.values():
        assert q["heightWitness"]<=.0001 and q["seam"]<=.001 and q["witness"]>0
    over={s:repeats["terrainB/"+str(s)]["bothWithShortAlign"] for s in (20,40)}
    integrationProblems=[l for l,q in live.items() if q["failed"]]
    contactProblems=[key for key,summary in dr.items() if key.startswith(("finalLive/","finalX/")) and (summary["all"]["offscreen"] or summary["all"]["below"])]
    status="C" if faults or regression else "B" if any(over.values()) or qualityProblems or integrationProblems or newHolds else "A"
    result=dict(outcome=status,qualityProblems=qualityProblems,regressions=regression,integrationQuality=integrationProblems,
        quality=sums,overruns=over,resourceProblems=sorted(set(faults)),movementDifferences=newHolds,caps=caps,contactExceptions=contactProblems,dragon=dr,
        optical=load(RESULTS/"replay14.json"),freshDVDTiming=load(RESULTS/"freshGS14.json")["runs"],
        controls=["A13 = archived B13","B14 = packing at the historical camera","repairX = selector only on top of B14","finalLive/finalPlay = integrated selector and dragon"])
    save(RESULTS/"decision14.json",result)
    print("Outcome",status,"quality",qualityProblems,"integration",integrationProblems,"resources",faults,"contact",contactProblems,flush=True)
if __name__=="__main__":
    for job in sys.argv[1:]:{"core":core,"profile":profiles,"decision":verdict}[job]()
