"""Publish compact, asset-free evidence and the exact generated production diff."""
import csv
import difflib
import zipfile
from lab14 import *
import package14 as pkg
PUBLIC=D/"results"

def screening():
    import timing14
    import compare14
    labels={"terrainA":"nw-40-pre_10_1_0",**{a:"nw-40-screen_10_1_0" for a in ("direct","retain","grid","bounds","certified")}}
    data={}
    for arm,label in labels.items():
        t=timing14.reduce(arm,label)
        rec=load(RESULTS/arm/"build.json")
        data[arm]=dict(elf=rec["elf"],revision=rec["revision"],source=t["source"],visible=t["groups"]["visible"]["service"],
            counts={s:t["groups"][s]["service"] for s in timing14.STATES},pack={s:t["groups"][s]["pack"] for s in timing14.STATES})
        sizes=load(RESULTS/arm/"map.json")["sizes"]
        data[arm]["profiledLayout"]={k:sizes[k] for k in ("bss","loaded")}
        if arm!="terrainA":data[arm]["aligned"]=compare14.aligned("terrainA",arm,labels["terrainA"],label)
    save(RESULTS/"screen14.json",data)
    for name in ("pin14.json","fixed-input14.json","archival-counter14.json","threshold-offline14.json","screen14.json","profile14.json"):
        pkg.copyfile(RESULTS/name,PUBLIC/name)
def publish():
    index=pkg.record()
    names=("SOURCES.json","source.zip","pin14.json","screen14.json","archival-counter14.json","fixed-input14.json","hardest14.json",
           "profile-comparison14.json","threshold-offline14.json","memory14.json","vram14.json","quality14.json","paired14.json",
           "pooled14.json","repeats14.json","timing-index14.json","scene-cost14.json","replay14.json","decision14.json","gs-events14.json",
           "schedule14.json","scene14.json","journeys14.json","overhead14.json","seed-provenance14.json","travel14.json","affected14.json",
           "footprint-screen14.json","threshold-final14.json","freshGS14.json")
    for name in names:pkg.copyfile(RESULTS/name,PUBLIC/name)
    for path in RESULTS.glob("pad-redelivery-*.json"):pkg.copyfile(path,PUBLIC/path.name)
    for arm in index["builds"]:
        for name in ("build.json","map.json"):pkg.copyfile(RESULTS/arm/name,PUBLIC/arm/name)
    for directory in ("threshold-EE14","east14","fixed14","motion","dragon14","films14"):
        for path in (RESULTS/directory).rglob("*.json"):pkg.copyfile(path,PUBLIC/path.relative_to(RESULTS))
    for arm in ("terrainA","terrainB"):
        for p in (RESULTS/"timing14"/arm).glob("nw-*-q*.json"):pkg.copyfile(p,PUBLIC/p.relative_to(RESULTS))
    for arm in ("finalPlay","B14"):
        source=index["builds"]["minimalA" if arm=="finalPlay" else "A13"]["source"]
        dest=index["builds"][arm]["source"]
        lines=[]
        with zipfile.ZipFile(RESULTS/"source.zip") as z:
            for name in sorted(set(source)|set(dest)):
                if source.get(name)==dest.get(name):continue
                old=z.read(source[name]+"/"+name).decode().splitlines(True) if name in source else []
                new=z.read(dest[name]+"/"+name).decode().splitlines(True) if name in dest else []
                lines.extend(difflib.unified_diff(old,new,fromfile="A13/"+name,tofile=arm+"/"+name,n=0))
        (PUBLIC/(arm+"-runtime.diff")).write_text("".join(lines),encoding="utf-8",newline="\n")
    pkg.copyfile(pkg.OUT/(pkg.TAG+"_GS")/"finalLive-nw.png",PUBLIC/"live-nw.png")
    with (PUBLIC/"routes.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n");writer.writerow(("arm","route","visible service samples","mean ms","P95 ms","P99 ms","max ms","over","longest","lost periods","G95","scored","empty"))
        quality=load(RESULTS/"quality14.json")
        for key,row in sorted(load(RESULTS/"timing-index14.json").items()):
            arm,label=key.split("/");service=row["service"];q=quality["byRun"].get(key,quality["integrated"].get(label))
            writer.writerow([arm,label,*[service.get(k) for k in ("n","mean","p95","p99","peak","over","streak","lost")],q["passed"],q["passed"]+q["failed"],q["na"]])
    fields=("n","mean","median","p95","p99","peak","over","share","streak","lost")
    with (PUBLIC/"phases.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(("arm","route","population","timer","limit ms",*fields))
        for path in sorted((RESULTS/"timing14").glob("*/*.json")):
            data=load(path)
            for name,group in data["groups"].items():
                for timer in ("service","pack"):
                    writer.writerow([data["arm"],data["label"],name,timer,data["limit"],*[group[timer].get(k) for k in fields]])
    with (PUBLIC/"streaming.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(("arm","route","padded bytes issued","bytes installed","read requests","installed pages","stale completions","queued at end","in flight at end"))
        for path in sorted((RESULTS/"stream13").glob("*/*.json")):
            s=load(path)
            writer.writerow([path.parent.name,path.stem,s["bytesIssued"],s["bytesInstalled"],*[s["stats"].get(k,0) for k in ("issues","installs","late")],
                             s["terminal"]["missing"],int(s["terminal"]["inFlight"])])
if __name__=="__main__":
    for job in sys.argv[1:]:{"screen":screening,"final":publish}[job]()
