"""Match actual cameras and cuts. Repeat the forced-level and range trials on final art."""
from rollup16 import *
import itertools

POSE=("x","z","eye","yaw","pitch","px","pz","actorY","h","sample","phase","heading","clip","moved")
FIXED=[
    ("market",[(10,1),(110,3),(210,3),(310,3)]),
    ("valley",[(10,1),(810,3),(10,3),(910,3)])]


def trials():
    for run in (1,2):
        for name,cases in FIXED:
            for policy,parts in (cases if run==1 else reversed(cases)):
                yield name,run,policy,parts,f"{name}-cost{run}_{policy}_1_{parts}"


def run():
    matrix.use_disc(True)
    for name,i,policy,parts,lab in trials():launch("anchoredTrial",lab)


def samples(arm,lab,skip):
    path=RESULTS/arm/lab
    meta,_,rows=read(path)
    side=companion(path,rows)
    kept=rows[max(skip,meta["prepare"]):]
    assert all(not r["screen"]&1 for r in kept)
    return kept,side


def compare(rows,alt):
    # Report differences, including optical noise. Keep both full populations.
    assert len(rows)==len(alt)
    poses=[i for i,(r,q) in enumerate(zip(rows,alt)) if all(r[k]==q[k] for k in POSE)]
    cuts=[i for i in poses if rows[i]["tri"]==alt[i]["tri"] and
          np.array_equal(rows[i]["active"],alt[i]["active"])]
    def delta(indices):
        if not indices:return {}
        return {key:sum((rows[i][key]-alt[i][key]) for i in indices)/len(indices)/
                (MS if key in COSTS else 1.) for key in
                ("service","objectTicks","modelSend","drain","align","tri","decor","issued","objectBags","terrainBags")}
    return dict(n=len(rows),samePose=len(poses),sameCut=len(cuts),allSteps=delta(range(len(rows))),
                matched=delta(poses),commonCuts=delta(cuts))


def cold(rows):
    t=rows[0]
    return {k:t[k] if k in ("submitted","decor","rebuilt") else t[k]/MS
             for k in ("test16","expand16","submit16","object16","submitted","decor","rebuilt")}


def isolated():
    records={};summary=[]
    for name,cases in FIXED:
        grouped=defaultdict(list)
        for group,run,policy,parts,label in trials():
            if group!=name:continue
            live,side=samples("anchoredTrial",label,150)
            assert side["trial"]==policy//100
            p=RESULTS/"anchoredTrial"/label
            allrows=read(p)[2]
            companion(p,allrows)
            assert not any(r["reduced"] or r["dropped"] for r in allrows)
            if name=="market" and parts==3:
                assert all(r["submitted"]==r["n"+str(policy//100-1)] for r in live)
            ref,_=samples("anchoredTrial",f"{name}-cost{run}_10_1_1",150)
            match=compare(live,ref)
            assert match["n"]==match["samePose"]
            records[label]=dict(**match,cold=cold(allrows),each=distribution(live,COSTS+VILLAGE+RESOURCES+LEVELS))
            grouped[policy,parts].extend(live)
        base=grouped[10,1]
        for (policy,parts),rows in grouped.items():
            dist=distribution(rows,COSTS+VILLAGE+RESOURCES+LEVELS)
            diff=compare(rows,base)
            assert diff["n"]==diff["samePose"]
            entry=dict(name=name,policy=policy,parts=parts,n=len(rows),commonCuts=diff["sameCut"],
                       late=dist["late"],lost=dist["lost"],
                       **{k:dist[k]["mean"] for k in ("submitted","n0","n1","n2","decor","objectBags","issued","tri")},
                       **{k+"_"+s:dist[k][s] for k in VILLAGE+["service","align","drain","modelSend"] for s in BANDS},
                       deltaService=diff["allSteps"]["service"])
            summary.append(entry)
            print(name,policy,parts,len(rows),diff["sameCut"],entry["submitted"],entry["decor"],
                  round(entry["service_mean"],4),round(entry["deltaService"],4),flush=True)
    save_json(RESULTS/"isolated16.json",records)
    series(RESULTS/"isolated16.csv",summary)


def pairs(strict):
    groups=defaultdict(list)
    for g,a,l in jobs(("short","dvd","world","edges","high","state"),strict):
        if not l.endswith("_1_3") or a not in ("C16","CX"):continue
        control="compareB" if g=="world" else ("bx15" if g=="high" else "B15")
        ids=[(control,l)]
        if g in ("short","world") or (g=="dvd" and l.startswith("speed")):
            ids.append((a,l[:-1]+"1"))
        if any(not (RESULTS/b/k/"host.json").is_file() for b,k in ids):
            if strict:raise FileNotFoundError(l)
            continue
        if g not in ("short","world","dvd") or l.startswith("nw-"):continue
        for b,k in ids:
            skip=150 if g=="world" else 0
            rows,_=samples(a,l,skip)
            ref,_=samples(b,k,skip)
            match=compare(rows,ref)
            key="off" if a==b else "B15"
            groups[l].append(dict(control=key,**match))
            if match["samePose"]!=len(rows):print("Pose mismatch",l,key,match["samePose"],len(rows))
    save_json(RESULTS/"pairs16.json",groups)
    for name in ("B15","off"):
        items=[r for l,v in groups.items() for r in v if r["control"]==name]
        print(name,len(items),*[sum(r[k] for r in items) for k in ("n","samePose","sameCut")],flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="run":run()
        elif job=="isolated":isolated()
        elif job in ("pairs","partial"):pairs(job=="pairs")
        else:raise KeyError(job)
