"""Independent camera, frame-to-frame ground motion, pose and foundation checks."""
from matrix16 import *
import motion_dense15
import dragon14
import foot16


def label(site):
    if site.startswith("long"):return site+"_10_1_3"
    return site+("" if site in ("pad","revisit","relocate") else "-q1")+"_10_1_3"


def motion(site):
    name=label(site)
    arms=("bx15","CX") if site in HIGH else (("compareB","CX") if site in WORLD else ("B15","C16"))
    out=RESULTS/"motion16"/(site+".json")
    if out.exists():return
    rows={a:read(RESULTS/a/name)[2] for a in arms}

    def pose(a,k):
        return tuple(round(rows[a][i][v],4) for i in (k-1,k)
                     for v in ("x","z","eye","h","yaw","pitch","px","pz","moved"))

    def probe(a,mode,keys=None):
        target=RESULTS/("motion-"+mode+"15")/a/(name+".json")
        if target.exists():return read_json(target)
        return motion_dense15.evaluate(a,name,mode,keys)

    def totals(seq):
        return dict(frames=len(seq),rays=sum(r["n"] for r in seq),over1=sum(r["overPixel"] for r in seq),
                    over2=sum(r["over2px"] for r in seq),worst=max(seq,key=lambda r:r["maxPixels"],default=None))

    first,second=arms
    wide={a:{r["k"]:r for r in probe(a,"wide")} for a in arms}
    index={}
    for k in wide[first]:index.setdefault(pose(first,k),[]).append(k)
    pairs=[]
    for j,r in wide[second].items():
        choices=index.get(pose(second,j))
        if not choices:continue
        i=min(choices,key=lambda k:abs(j-k))
        l=wide[first][i]
        pairs.append(dict(i=i,j=j,old=l["maxPixels"],new=r["maxPixels"],delta=r["maxPixels"]-l["maxPixels"]))
    assert pairs,site
    top=sorted(pairs,key=lambda p:abs(p["delta"]),reverse=True)[:5]
    peaks=sorted(pairs,key=lambda p:max(p["old"],p["new"]),reverse=True)[:5]
    results={}
    for a,key in zip(arms,("i","j")):
        steps={r[key]+d for r in top+peaks for d in (-1,0,1)}
        if site=="interiorband":steps.update(range(134,157));steps.update(range(169,201))
        results[a]=dict(wide=totals(list(wide[a].values())),paired=totals(probe(a,"paired",steps)))
    save_json(out,dict(arms=arms,matched=len(pairs),largestDelta=top,largestEither=peaks,runs=results))
    print("Pair",site,len(pairs),top[0],flush=True)


def series(job,sites):
    for site in sites:
        arm="CX" if site in HIGH+WORLD else ("returnC" if site.endswith("-east") else ("tripC" if site.startswith("long") else "C16"))
        lab=label(site)
        if not (RESULTS/arm/lab/"H16.bin.gz").exists():continue
        if job=="motion":motion(site)
        if job=="pose" and not (RESULTS/"dragon14"/arm/(lab+".json")).exists():dragon14.inspect(arm,lab)
        if job=="foot":
            path=RESULTS/"foot16"/arm/(lab+".json")
            if not path.exists() or read_json(path).get("schema")!=3:foot16.inspect(arm,lab)


CORE=["pad","speed20","speed40","pivot","slope","ridge","blind","border","revisit","relocate"]
PAIRS=HIGH+["speed40","slope","pad","nw-40","dense","land","soar","shuttle","walkway"]
if __name__=="__main__":
    for job in sys.argv[1:]:
        assert job in ("motion","pose","foot")
        series(job,PAIRS if job=="motion" else CORE+HIGH+EDGES+WORLD+LONG)
