"""Pool matched cameras for the net cost table. Keep each route and repeat explicit."""
from cost16 import *


def collect(strict=True):
    batches=defaultdict(list)
    checks=[];segments=defaultdict(list)
    for group,a,l in jobs(("short","dvd","world"),strict):
        if not (a in ("CX","C16") and l.endswith("_1_3") and (group=="world" or l.startswith("speed"))):continue
        old="compareB" if group=="world" else "B15"
        if not all((RESULTS/arm/label/"host.json").exists() for arm,label in [(old,l),(a,l[:-1]+"1")]):
            if strict:raise ValueError((a,l))
            continue
        skip=150 if group=="world" else 0
        who=[(old,l),(a,l[:-1]+"1"),(a,l)]
        arrays=[]
        for arm,key in who:
            rows,side=samples(arm,key,skip)
            arrays.append(rows)
        oldRows,disabled,full=arrays
        assert len(oldRows)==len(disabled)==len(full)
        samePose=[i for i in range(len(full)) if all(
            oldRows[i][k]==disabled[i][k]==full[i][k] for k in POSE)]
        common=[i for i in samePose if all(r[i]["tri"]==full[i]["tri"] and
            np.array_equal(r[i]["active"],full[i]["active"]) for r in arrays[:2])]
        samePlan=[i for i in common if all(np.array_equal(r[i]["plan"],full[i]["plan"]) for r in arrays[:2])]
        checks.append(dict(arm=a,label=l,n=len(full),pose=len(samePose),jointCut=len(common),jointPlan=len(samePlan)))
        # A same-index control is admissible only when its pose, geometry
        # and requested cut match. Retain all other frames in strata16.
        if not samePlan:
            raise ValueError(f"No common terrain and camera for {l}")
        locations=(l.split("-")[0],"world" if group=="world" else "regular")
        switches={event[0] for event in side["switches"]}
        for i in samePlan:
            b,o,c=(rr[i] for rr in arrays)
            assert b["k"]==o["k"]==c["k"]
            for key in locations:
                batches[key].append((b,o,c))
            action="tier" if c["k"] in switches else ("inOut" if c["changes"] else "heldList")
            sizes="empty" if not c["submitted"] else "upTo16" if c["submitted"]<=16 else "17to48" if c["submitted"]<=48 else "over48"
            work="none" if not c["decor"] else "1to512" if c["decor"]<=512 else "513to1536" if c["decor"]<=1536 else "1537to2560" if c["decor"]<=2560 else "over2560"
            for band in ("action/"+action,"sites/"+sizes,"triangles/"+work):
                segments[band].append((l,b,o,c))
    summary=[];cost=[]
    for key,triples in batches.items():
        control,off,active=map(list,zip(*triples))
        dbase=distribution(control,COSTS+RESOURCES)
        doff=distribution(off,COSTS+RESOURCES)
        stats=distribution(active,COSTS+VILLAGE+RESOURCES+LEVELS+["copied","copies"])
        difference=dist([(c["service"]-o["service"])/MS for b,o,c in triples])
        prior=dist([(c["service"]-b["service"])/MS for b,o,c in triples])
        summary.append(dict(route=key,n=len(active),B15=dbase["service"]["mean"],off=doff["service"]["mean"],
            mean=stats["service"]["mean"],over10=stats["over10"],late=stats["late"],lost=stats["lost"],
            **{s:stats["service"][s] for s in ("p95","p99","peak")},
            **{k:stats[k]["mean"] for k in VILLAGE+["n0","n1","n2","tri0","tri1","tri2","reused","rebuilt","submitted","decor","objectBags","issued","tri"]},
            **{k+"Max":stats[k]["peak"] for k in ("submitted","decor","test16","expand16","submit16","object16")},
            **{"changeOff_"+s:difference[s] for s in BANDS},**{"changeB15_"+s:prior[s] for s in BANDS}))
        for label,samples16 in (("B15",dbase),("off",doff),("C16",stats)):
            for field,obj in samples16.items():
                if isinstance(obj,dict):cost.append(dict(route=key,program=label,field=field,n=len(active),**obj))
    effect=[];extremes=[]
    for group,items in sorted(segments.items()):
        keys=("service","align","drain","modelSend","objectTicks","objectBags","issued","terrainBags","pack","io")
        for control,col in (("dragon",2),("B15",1)):
            def difference(item,k):
                return (item[3][k]-item[col][k])/(MS if k in COSTS else 1)
            measures={key:dist([difference(item,key) for item in items]) for key in keys}
            effect.append(dict(segment=group,control=control,n=len(items),
                **{k:sum(item[3][k] for item in items)/len(items)/(MS if k in VILLAGE else 1)
                   for k in ("submitted","decor","n0","n1","n2","rebuilt","copied",*VILLAGE)},
                **{f"{k}Delta_{b}":v[b] for k,v in measures.items() for b in BANDS}))
            for key in ("service","align","modelSend"):
                item=max(items,key=lambda q:difference(q,key))
                label,_,_,r=item
                extremes.append(dict(segment=group,control=control,field=key,label=label,k=r["k"],
                    delta=difference(item,key),ref=item[col][key]/MS,candidate=r[key]/MS,
                    **{k:r[k] for k in ("submitted","decor","rebuilt","copied","changes","tri")},
                    **{k:r[k]/MS for k in ("service","align","modelSend","io",*VILLAGE)}))
    series(RESULTS/"effect16.csv",effect)
    series(RESULTS/"largest16.csv",extremes)
    series(RESULTS/"matched16.csv",checks)
    series(RESULTS/"routes16.csv",summary)
    series(RESULTS/"breakdown16.csv",cost)
    print("Triplet counts",len(checks),{k:sum(r[k] for r in checks) for k in ("n","pose","jointCut","jointPlan")},flush=True)


def opening(strict=True):
    rates=defaultdict(list);cold=[]
    for group,a,l in jobs(TIMED,strict):
        if a not in ("C16","CX","tripC","returnC"):continue
        p=RESULTS/a/l
        m,_,rows=read(p)
        side=companion(p,rows)
        t=reduce(a,l)
        stats=t["pop"]["visible"]
        if not stats["n"]:continue
        key="full" if l.endswith("_3") else ("actor" if l.endswith("_1") else "bare")
        rates[key].append(t["init"])
        if key!="full":continue
        first=next((r for r in rows if r["submitted"]),None)
        if first is None:continue
        k=first["k"]
        cold.append(dict(arm=a,label=l,k=k,init=t["init"],
            phase="preparation" if k<m["prepare"] else ("panel" if first["screen"]&1 else "visible"),
            submitted=first["submitted"],rebuilt=first["rebuilt"],triangles=first["decor"],
            **{key:first[key]/MS for key in VILLAGE}))
    series(RESULTS/"cold16.csv",cold)
    report=dict(sceneInit={k:dict(n=len(v),**dist(v)) for k,v in rates.items()},
                firstNonEmpty={k:dist([r[k] for r in cold]) for k in VILLAGE},firstCount=len(cold))
    save_json(RESULTS/"init16.json",report)
    print("Scene initialisation",report["sceneInit"],flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="opening":opening()
        elif job in ("partial","final"):collect(job=="final")
        else:raise KeyError(job)
