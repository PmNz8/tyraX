"""Freeze all the actual EE source bytes and immutable build details. No game assets in Git."""
import zipfile
import shutil
import importlib.metadata
from matrix16 import *


def blob(out,name,data):
    zi=zipfile.ZipInfo(name)
    zi.compress_type=zipfile.ZIP_DEFLATED
    out.writestr(zi,data,compresslevel=5)


def tree(root):
    return {f.relative_to(root).as_posix():dict(bytes=f.stat().st_size,sha256=sha(f))
            for f in sorted(root.rglob("*")) if f.is_file() and "__pycache__" not in f.parts}


def record():
    sources={}
    builds={}
    with zipfile.ZipFile(PARENT/"results/source.zip") as old:
        for folder in sorted((WORK/"builds").glob("*/build.json")):
            arm=folder.parent.name;rec=read_json(folder)
            assert sha(folder)==sha(RESULTS/arm/"build.json")
            assert sha(folder.parent/"H6.elf")==rec["elf"]
            for name,h in rec["source"].items():
                assert Path(name).name==name
                key=h+"/"+name
                local=WORK/"build"/arm/"src"/name
                data=local.read_bytes() if local.is_file() else old.read(key)
                assert hashlib.sha256(data).hexdigest()==h
                sources[key]=data
            builds[arm]=dict(commit=rec["revision"],source=rec["source"],input=rec["input"],elf=rec["elf"],
                config=rec["preamble"],logger=rec["logger"],render=rec["render"],
                receipt=sha(folder),layout=sha(folder.parent/"map.json"),mode=rec.get("mode16","exact"),
                catalogue=rec.get("catalogue16","default" if rec.get("settlements") else None))
    archive=RESULTS/"source.zip"
    with zipfile.ZipFile(archive,"w") as out:
        for key,data in sorted(sources.items()):blob(out,key,data)
    release=builds["minC"]["commit"]
    for k in RELEASE:assert builds[k]["commit"]==release
    gate=read_json(GATE/"gate.json")
    inputs=read_json(GATE/"inputs.json")
    assert builds["minC"]["elf"]==read_json(RESULTS/"dvd16.json")["files"]["TYRAX.ELF"]["sha256"]
    source=dict(stage=16,base=inputs["pr"],control=inputs["measured"],commit=release,selected="minC",
                diagnostic="C16",release=list(RELEASE),builds=builds,disc=read_json(RESULTS/"dvd16.json"),
                baseline=read_json(GATE/"replay/candidate.json"),profile=inputs["profile"],archive=sha(archive),
                inputs=inputs["assets"],assets=tree(WORK/"assets"),
                python=sys.version,dependencies={k:importlib.metadata.version(k) for k in ("numpy","Pillow","psutil")})
    save_json(RESULTS/"SOURCES.json",source)
    print("Source sets",len(builds),"unique members",len(sources),source["archive"])
    return source


def inventory():
    index=read_json(RESULTS/"SOURCES.json")
    records={}
    interrupted={}
    for p in sorted(RESULTS.glob("*/*/run.json")):
        arm,label=p.parent.parts[-2:]
        run=read_json(p)
        if arm=="interrupted15":
            # Never mix a pause before the guest started with emulator results.
            # Preserve the log hashes, outcome and identity of the retry.
            reason=read_json(p.parent/"reason.json")
            assert reason["gameSamples"]==0 and not (p.parent/"H6.bin.gz").exists()
            retry=RESULTS/reason["arm"]/reason["label"]
            new=read_json(retry/"run.json")
            assert all(new[k]==run[k] for k in ("elf","config","disc","profile"))
            assert (retry/"host.json").exists()
            interrupted[label]=dict(reason=reason,files=tree(p.parent))
            continue
        assert (p.parent/"host.json").is_file(),p
        assert run["elf"]==index["builds"][arm]["elf"]
        assert run["disc"] in (index["baseline"]["sha256"],index["disc"]["sha256"])
        assert run["profile"]==index["profile"]
        item=dict(elf=run["elf"],disc=run["disc"],configuration=run["config"],hostfs=run["hostfs"],
                  files=tree(p.parent))
        cap=WORK/"runs"/arm/label/"elf/H6.gs"
        if cap.exists():
            assert cap.stat().st_size%(448*448*4)==0
            item["gs"]=dict(raw=sha(cap),bytes=cap.stat().st_size,frames=cap.stat().st_size//(448*448*4))
        records[arm+"/"+label]=item
    save_json(RESULTS/"RUNS.json",records)
    save_json(RESULTS/"INTERRUPTED.json",interrupted)
    print("Bound optical launches",len(records))


def publish(relatives):
    for rel in relatives:
        src=RESULTS/rel;dst=D/"results"/rel
        assert src.is_file() and src.suffix in (".zip",".csv",".json",".svg",".md")
        if src.suffix==".zip":assert rel=="source.zip"
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src,dst)
        assert sha(src)==sha(dst)


def public_sources():
    index=read_json(RESULTS/"SOURCES.json")
    publish(["SOURCES.json","source.zip","dvd16.json","models.json","shifts.json",
        "catalogues/packed.json","envelope16/packed-3584-catalogue.json","predecessor16.json",
        "catalogues/anchored.json","envelope16/anchored-3584-catalogue.json","siting16.json","foundation16.json","returnChecks16.json"]+
        [arm+"/"+f for arm in index["builds"] for f in ("build.json","map.json")])


if __name__=="__main__":
    for job in sys.argv[1:]:
        {"sources":record,"runs":inventory,"publish":public_sources}[job]()
