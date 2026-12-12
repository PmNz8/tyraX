"""Rebuild archived stage 16 EE translation units and the whole DVD in a fresh directory."""
import argparse
import subprocess
import shutil
import sys
import zipfile
from paths16 import *

PUBLIC=D/"results"


def validate(root,manifest="PACKAGE16.json"):
    expected=read_json(root/manifest)
    for name,item in expected["files"].items():
        p=(root/name).resolve()
        assert p.is_relative_to(root) and p.stat().st_size==item["bytes"],name
        assert sha(p)==item["sha256"],name
    return len(expected["files"])


def verify_inputs(index):
    print("Private files checked",validate(GATE),flush=True)
    for key,p in (("master",MAP/"gen/H2-32768.f32"),("pages",MAP/"pages64.bin")):
        record=index["inputs"][key]
        assert p.stat().st_size==record["bytes"] and sha(p)==record["sha256"],p
    assert sha(PUBLIC/"source.zip")==index["archive"]
    with zipfile.ZipFile(PUBLIC/"source.zip") as z:
        members=set()
        for arm,b in index["builds"].items():
            assert sha(PUBLIC/arm/"build.json")==b["receipt"] and sha(PUBLIC/arm/"map.json")==b["layout"]
            for name,h in b["source"].items():
                assert Path(name).name==name
                key=h+"/"+name
                if key not in members:
                    assert hashlib.sha256(z.read(key)).hexdigest()==h
                    members.add(key)
        assert members==set(z.namelist())
    for arm in index["builds"]:
        payload(read_json(PUBLIC/arm/"build.json"))
    print("Archived sources verified",len(members),"input images",len(index["builds"]),flush=True)


def assets_for(rec):
    if rec.get("settlements"):
        v=rec.get("catalogue16","default")
        return "library.bin" if v=="default" else v+".bin"
    return None


def payload(rec):
    base=(GATE/"kit/large-maps-6/media/base.f32").read_bytes()
    assert len(base)==66564
    data=base+bytes(60)
    if rec["render"]:
        name=assets_for(rec)
        if name:
            file=WORK/"assets"/name
            if not file.exists():file=GATE/"assets"/name
            assert sha(file)==rec["scene"]
            data+=file.read_bytes()
        else:
            assert sha(MEDIA/"scene.bin")==rec["scene"] and sha(MEDIA/"anchor170.f32")==rec["anchors"]
            data+=(MEDIA/"scene.bin").read_bytes()+(MEDIA/"anchor170.f32").read_bytes()
    assert hashlib.sha256(data).hexdigest()==rec["input"]
    return data


def regenerate(index):
    import world16,catalogue16
    world16.assemble()
    catalogue16.catalogue("packed",3584)
    for name in ("library.bin","world16.hpp","packed.bin","packed.hpp"):
        assert sha(WORK/"assets"/name)==sha(GATE/"assets"/name),name
    if index["builds"]["minC"]["catalogue"]=="anchored":
        import supports16
        supports16.build()
        assert sha(WORK/"assets/anchored.bin")==sha(GATE/"assets/anchored.bin")
    import build16
    recipes={}
    for arm in index["release"]:
        rec=read_json(PUBLIC/arm/"build.json")
        units,_,pre=build16.sources(rec["parent16"],rec["mode16"],rec["cap16"],rec["flow"],rec["catalogue16"])
        assert pre==rec["preamble"] and set(units)==set(rec["source"])
        assert all(hashlib.sha256(v).hexdigest()==rec["source"][k] for k,v in units.items()),arm
        recipes[arm]=len(units)
    return recipes


def restore(index,arm):
    sys.path.insert(0,str(GATE/"kit/large-maps-12"))
    import restore12,restore10,ee_build
    ee_build.D=GATE/"kit/large-maps-4"
    out=WORK/"builds"/arm
    assert not out.exists(),out
    b=index["builds"][arm]
    assert sha(PUBLIC/arm/"build.json")==b["receipt"]
    restore10.R=PUBLIC
    restore10.payload=payload
    restore10.restore(arm,out,index)
    shutil.copyfile(PUBLIC/arm/"map.json",out/"map.json")
    assert sha(out/"H6.elf")==b["elf"]
    assert sha(out/"input.bin")==b["input"]
    for s in ("build.json","map.json"):
        assert sha(out/s)==sha(PUBLIC/arm/s)
        write(RESULTS/arm/s,(out/s).read_bytes())
    return b["elf"]


def master(index,control=False):
    key,arm,name=("baseline","minB","baseline") if control else ("disc","minC","candidate")
    dvd=WORK/(name+".iso")
    assert not dvd.exists(),dvd
    subprocess.run([sys.executable,"-B",GATE/"kit/large-maps-6/disc6.py",MAP,WORK/("writer-"+name),
                    WORK/"builds"/arm/"H6.elf",dvd],check=True)
    assert read_json(dvd.with_suffix(".json"))==index[key] and sha(dvd)==index[key]["sha256"]
    return sha(dvd)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,default=PUBLIC)
    parser.add_argument("--art",action="store_true",help="Repack all authored assets and regenerate all final units")
    parser.add_argument("--dvd",action="store_true")
    parser.add_argument("--all",action="store_true",help="Recompile all measured programs and both optical discs")
    parser.add_argument("arms",nargs="*")
    args=parser.parse_args()
    globals()["PUBLIC"]=args.source.resolve()
    index=read_json(PUBLIC/"SOURCES.json")
    verify_inputs(index)
    rec={"package":sha(GATE/"PACKAGE16.json"),"archive":index["archive"],"source":index["commit"]}
    if args.art or args.all:
        pkg=read_json(GATE/"PACKAGE16.json")
        assert sha(Path(shutil.which("g++")))==pkg["hostCompiler"]
        rec["regenerated"]=regenerate(index)
    # Replicate the metadata used by the independent interpreters of the raw traces.
    for rel in ("models.json","world.json","catalogues/packed.json","SOURCES.json","dvd16.json"):
        if (PUBLIC/rel).is_file() and not (RESULTS/rel).exists():
            write(RESULTS/rel,(PUBLIC/rel).read_bytes())
    for p in (GATE/"kit/large-maps-16/results/catalogues").glob("*.json"):
        dest=RESULTS/"catalogues"/p.name
        if not dest.exists():write(dest,p.read_bytes())
    arms=list(index["builds"]) if args.all else args.arms
    assert len(set(arms))==len(arms) and set(arms)<=index["builds"].keys()
    assert not args.dvd or "minC" in arms
    rec["programs"]={arm:restore(index,arm) for arm in arms}
    if args.dvd or args.all:rec["disc"]=master(index)
    if args.all:rec["baseline"]=master(index,True)
    receipt="all" if args.all else ("-".join(arms) if len(arms)<=6 else "selected")
    save_json(RESULTS/("rebuilt-"+receipt+".json"),rec)


if __name__=="__main__":
    main()
