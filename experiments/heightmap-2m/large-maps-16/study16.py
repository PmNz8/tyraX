"""Produce traceable exploratory and release comparisons without mixing populations."""
import csv
from collections import Counter,defaultdict
from media16 import *
from rollup16 import BANDS,series,plan


def early(root):
    # This directory or the extracted C16a.zip is self-contained for this reduction.
    source=root/"results"
    idx=read_json(source/"SOURCES.json")
    runs=read_json(source/"RUNS.json")
    timings=[];contrasts=[];camera=[]
    for arm in ("screen","shift0","shift1","shift2","shift3","tune","richer","lanes","packed"):
        for p in sorted((source/"stats16"/arm).glob("*.json")):
            key=arm+"/"+p.stem;info=runs[key]
            if int(info["configuration"].split()[-1]):continue
            rec=read_json(p)
            assert rec["trace"]==info["files"]["H6.bin.gz"]["sha256"]
            assert idx["builds"][arm]["elf"]==info["elf"]
            v=rec["pop"]["visible"]
            fields=("submitted","n0","n1","n2","decor","reused","rebuilt","service","expand16","test16","submit16","object16")
            timings.append(dict(arm=arm,label=p.stem,variant=rec["trial"],steps=v["n"],switches=rec["switches"],
                reduced=rec["reduced"],dropped=rec["dropped"],lost=v["lost"],late=v["late"],
                **{f+"_"+stat:v[f][stat] for f in fields for stat in BANDS},trace=rec["trace"]))
    for p in sorted((source/"transitions16").glob("*/*.json")):
        d=read_json(p);summary=d["summary"]["all"]
        contrasts.append(dict(route=p.stem,before=d["armA"],current=d["armB"],n=summary["n"],
            unpaired=len(d["unpaired"]),rejected=sum(d["mismatch"].values()),
            **{f+"_"+stat:summary[f][stat] for f in ("strong","pixels") for stat in BANDS}))
    for arm in ("tune","packed"):
        for p in sorted((source/"foot16"/arm).glob("*.json")):
            g=read_json(p)
            camera.append(dict(arm=arm,route=p.stem,poses=g["poses"],cuts=g["cuts"],intersections=g["intersections"],
              exposed=g["exposed"],blocked=len(g["blocked"]),blockedPoses=len({k for k,j in g["blocked"]})))
    series(RESULTS/"screen16.csv",timings)
    series(RESULTS/"schemes16.csv",contrasts)
    series(RESULTS/"lanes16.csv",camera)
    legacy=read_json(source/"spatial16.json")
    evidence=dict(submission=idx["commit"],inventory=sha(source/"RUNS.json"),launches=len(runs),
                  frames=sum(v.get("gs",{}).get("frames",0) for v in runs.values()),
                  sourceArchive=idx["archive"],baseline=idx["baseline"]["sha256"],disc=idx["disc"]["sha256"],
                  checksums={k:sha(source/k) for k in ("shifts.json","spatial16.json","memory16.json","strata16.json")},
                  selected=read_json(source/"strata16.json")["C16-full/visible"]["service"],
                  complete=read_json(source/"memory16.json")["totals"],foundations=legacy["foundations"])
    save_json(RESULTS/"pilot16.json",evidence)
    print("Short trials",len(timings),"contrast routes",len(contrasts),"camera checks",len(camera),flush=True)


def coverage():
    records=[];other=Counter();groups=defaultdict(list)
    for _,a,l in plan(("depth",)):
        if a!="idC" or l.startswith("far"):continue
        name=l.split("-")[0]
        local=RESULTS/a/l
        idrows=read(local)[2];ids=companion(local,idrows,True)
        timed=RESULTS/"CX"/(name+"-q1_10_1_3")
        info,_,rows=read(timed)
        live=companion(timed,rows,True)
        shots=read_json(RESULTS/"pixels16"/a/(l+".json"))
        assert len(rows)==len(idrows)
        for shot in shots["frames"]:
            k=shot["k"];r=rows[k]
            if k<max(150,info["prepare"]) or r["screen"]&1:
                other["leadIn"]+=1
                continue
            if not all(same(rows[j],idrows[j]) and ids["history"][j]==live["history"][j] for j in (k-1,k)):
                other["unmatched"]+=1
                continue
            assert r["submitted"]==shot["submitted"] and r["decor"]==shot["total"]
            hidden=r["submitted"]-shot["seen"]
            tiles=sum(g["pixels"]>0 for g in shot["groups"].values())
            record=dict(route=name,k=k,height=r["h"],submitted=r["submitted"],visible=shot["seen"],zeroPixel=hidden,
                visibleGroups=tiles,groups50=sum(g["pixels"]>=50 for g in shot["groups"].values()),
                groups50and3=sum(g["pixels"]>=50 and g["objects"]>=3 for g in shot["groups"].values()),
                totalTriangles=r["decor"],zeroPixelTriangles=shot["hiddenTriangles"],pixels=shot["pixels"],
                **{f"n{i}":r[f"n{i}"] for i in range(3)},**{f"seen{i}":shot["visibleByLOD"][i] for i in range(3)},
                **{f:r[f]/MS for f in VILLAGE+["modelSend","drain","align","service"]})
            records.append(record)
            for key in ["all","route/"+name,
                        "sent/"+("none" if not r["submitted"] else "1-16" if r["submitted"]<=16 else "17-48" if r["submitted"]<=48 else "over48"),
                        "visibility/"+("noneSent" if not r["submitted"] else "noneSeen" if not shot["seen"] else "someHidden" if hidden else "allSeen")]:
                groups[key].append(record)
    series(RESULTS/"linked16.csv",records)
    summary={}
    for kind,subset in sorted(groups.items()):
        s={k:dist([r[k] for r in subset]) for k in subset[0] if k not in ("k","route")}
        summary[kind]=dict(n=len(subset),values=s,
                           fractionZeroSites=sum(r["zeroPixel"] for r in subset)/max(1,sum(r["submitted"] for r in subset)),
                           fractionZeroTriangles=sum(r["zeroPixelTriangles"] for r in subset)/max(1,sum(r["totalTriangles"] for r in subset)))
    save_json(RESULTS/"linked16.json",dict(included=len(records),excluded=other,summaries=summary))
    print("Matched ordinary and depth-coded views",len(records),"excluded",dict(other),flush=True)


def fixture(check=None):
    rows=[];anchor=None;key="speed20-q1_10_1_3"
    for src,root in [("release",RESULTS)]+([("recovery",check/"game/results")] if check else []):
        for suffix in ("q1","q2"):
            label=key.replace("q1",suffix)
            for arm,parts in (("C16",3),("C16",1),("B15",3)):
                if src=="recovery" and (arm!="C16" or parts!=3):continue
                folder=root/arm/(label[:-1]+str(parts))
                _,_,rr=read(folder)
                c=companion(folder,rr,True)
                data=read_json(folder/"run.json")
                assert not int(data["config"].split()[-1])
                k=341;r=rr[k]
                if anchor is None:anchor=(rr,c["history"][k],data["elf"])
                exact=all(same(rr[j],anchor[0][j]) for j in (k-1,k))
                identical=bool(c and c["history"][k]==anchor[1] and data["elf"]==anchor[2])
                rows.append(dict(input=src,arm=arm,label=folder.name,k=k,exact=exact,exactBuildings=identical,
                    change=r.get("changes"),rebuilt=r["rebuilt"],terrain=r["tri"],submitted=r["submitted"],decor=r["decor"],
                    **{key:r[key]/MS for key in ["service","interval","align","modelSend","drain","objectTicks","io"]},
                    read=r["start"]!=NONE,disc=data["disc"],trace=sha(folder/"H6.bin.gz")))
    series(RESULTS/"step341.csv",rows)
    print("Compared",len(rows),"captures of the same step",flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="early":early(Path(os.environ["H16_RESEARCH"]))
        elif job=="coverage":coverage()
        elif job=="fixture":fixture()
        elif job.startswith("repeat="):fixture(Path(job[7:]))
        else:raise KeyError(job)
