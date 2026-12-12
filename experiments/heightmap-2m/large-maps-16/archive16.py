"""Verify every launch before preserving its measurement files. Owner use only."""
import gzip
import argparse
import zipfile
import shutil
from collections import Counter
from paths16 import *


def digest_stream(f):
    v=hashlib.sha256()
    for chunk in iter(lambda:f.read(1024*1024),b""):v.update(chunk)
    return v.hexdigest()


def verified_members(work):
    results=work/"results"
    idx=read_json(results/"SOURCES.json")
    logs=read_json(results/"RUNS.json")
    assert set(logs)=={p.parent.relative_to(results).as_posix() for p in results.glob("*/*/run.json")
                       if p.parent.parent.name!="interrupted15"}
    live=work/"runs"
    checks=Counter()
    for name,v in sorted(logs.items()):
        root=live/name
        assert root.resolve().is_relative_to(live.resolve())
        a,l=name.split("/")
        assert sha(root/"elf/H6.elf")==v["elf"]==idx["builds"][a]["elf"]
        for p,row in v["files"].items():
            f=results/name/p
            assert f.stat().st_size==row["bytes"] and sha(f)==row["sha256"],f
        # Compare original uncompressed streams to their gzip equivalents.
        for key in ("H6.bin","H6.xyz","H16.bin"):
            p=root/"elf"/key;z=results/name/(key+".gz")
            if p.exists() and p.stat().st_size:
                with gzip.open(z,"rb") as f:assert digest_stream(f)==sha(p),p
                checks[key]+=1
            else:assert not z.is_file(),z
        for key in ("H6.done","H7.sum"):
            if (root/"elf"/key).exists():
                assert sha(root/"elf"/key)==sha(results/name/key),name
        p=root/"elf/H6.gs"
        if "gs" in v:
            assert p.stat().st_size==v["gs"]["bytes"] and sha(p)==v["gs"]["raw"]
            checks["frames"]+=v["gs"]["frames"]
            yield f"runs/{name}/elf/H6.gs",p
        else:assert not p.exists() or not p.stat().st_size
        for rel in ("data/PCSX2/inis/PCSX2.ini","emulog.txt","elf/H6.cfg","stdout.txt"):
            f=root/rel
            if f.is_file():yield f"runs/{name}/{rel}",f
        checks["complete"]+=1
    print("Compared with PCSX2 raw files",dict(checks),flush=True)
    for d in ("results","shots"):
        yield from folder(work/d,d)
    for f in work.glob("*.log"):
        # A separate work directory holds the archive logs.
        if f.is_file() and not f.name.startswith("archive-"):yield "logs/"+f.name,f


def folder(path,name):
    if not path.is_dir():return
    for p in sorted(path.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            assert p.resolve().is_relative_to(path.resolve())
            yield name+"/"+p.relative_to(path).as_posix(),p


def pack(output,files):
    output=output.resolve()
    temp=output.with_suffix(output.suffix+".part")
    assert not output.exists() and not temp.exists()
    output.parent.mkdir(exist_ok=True,parents=True)
    contents={}
    with zipfile.ZipFile(temp,"x",allowZip64=True) as z:
        for name,p in files:
            assert p.is_file() and not p.is_symlink() and p.resolve()!=temp
            if name=="inputs/pages64.bin":
                assert p.resolve()==(MAP/"pages64.bin").resolve()
                assert sha(p)=="71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23"
            else:assert p.suffix.lower() not in (".ps2",".bios",".rom",".bin",".mcd",".iso",".nvm",".mec"),p
            assert name not in contents and not Path(name).is_absolute() and ".." not in Path(name).parts
            assert "\\" not in name
            kind=zipfile.ZIP_STORED if p.suffix.lower() in (".gz",".zip",".mp4",".png") else zipfile.ZIP_DEFLATED
            z.write(p,name,compress_type=kind,compresslevel=2 if kind==zipfile.ZIP_DEFLATED else None)
            contents[name]=dict(bytes=p.stat().st_size,sha256=sha(p))
            if len(contents)%1000==0:print("Packed",len(contents),name,flush=True)
        assert "INDEX16.json" not in contents
        z.writestr("INDEX16.json",json.dumps(contents,sort_keys=True,indent=2)+"\n",compress_type=zipfile.ZIP_DEFLATED)
    assert verify(temp)==contents
    temp.replace(output)
    result=dict(name=output.name,sha256=sha(output),bytes=output.stat().st_size,
                original=sum(r["bytes"] for r in contents.values()),members=len(contents))
    output.with_suffix(output.suffix+".sha256").write_text(result["sha256"]+"  "+output.name+"\n",encoding="ascii")
    print("Delivered",result,flush=True)
    return result


def verify(file):
    with zipfile.ZipFile(file) as z:
        index=json.loads(z.read("INDEX16.json"))
        assert set(z.namelist())==set(index)|{"INDEX16.json"} and len(z.infolist())==len(index)+1
        for name,expected in index.items():
            assert z.getinfo(name).file_size==expected["bytes"]
            with z.open(name) as f:assert digest_stream(f)==expected["sha256"],name
    print("Verified",file.name,len(index),flush=True)
    return index


def pilot(work,recovery):
    assert (work/"results/spatial16.json").is_file()
    old=read_json(work/"results/SOURCES.json")
    built=recovery/"test/game/results/rebuilt-all.json"
    assert read_json(built)["disc"]==old["disc"]["sha256"]
    assert sha(work/"pilot"/(TAG+"_DVD.iso"))==old["disc"]["sha256"]
    yield "recovered/rebuilt-all.json",built
    yield "odtworzenie-C16a.zip",work/"pilot/odtworzenie.zip"
    yield from verified_members(work)


def offline_sources():
    # Keep the large inputs independently movable. Distribute only the build
    # tools and licences used here, excluding the debugger and its Python tree.
    idx=read_json(RESULTS/"SOURCES.json")
    for rel,key in (("gen/H2-32768.f32","master"),("pages64.bin","pages")):
        f=MAP/rel
        assert sha(f)==idx["inputs"][key]["sha256"]
        assert f.stat().st_size==idx["inputs"][key]["bytes"]
        yield "inputs/"+rel,f
    compiler=MAP.parent/"tools/mingw64"
    for sub in ("include","lib","libexec","licenses","x86_64-w64-mingw32"):
        for name,p in folder(compiler/sub,"tools/mingw64/"+sub):
            if p.name in ("f951.exe","lto-dump.exe"):continue
            assert p.suffix.lower() not in (".pem",".key",".pfx",".crt",".zip")
            yield name,p
    for name in ("g++.exe","gcc.exe","as.exe","ld.exe","ar.exe","ranlib.exe","nm.exe","objdump.exe",
                 "libstdc++-6.dll","libgcc_s_seh-1.dll","libwinpthread-1.dll","libatomic-1.dll","libgomp-1.dll"):
        yield "tools/mingw64/bin/"+name,compiler/"bin"/name
    yield "tools/mingw64/build-info.txt",compiler/"build-info.txt"


def offline(path):
    report=pack(path,offline_sources())
    index=verify(path)
    report.update(inputs={k:v for k,v in index.items() if k.startswith("inputs/")},
                  host=index["tools/mingw64/bin/g++.exe"],inventory=len(index))
    save_json(RESULTS/"offline16.json",report)


def replay_members(root):
    # Repeats live outside the timing populations and cannot satisfy an
    # ordinary matrix slot. Keep the emulator logs with the timing evidence.
    game=root/"game"
    cfg="data/PCSX2/inis/PCSX2.ini"
    expected=read_json(RESULTS/"SOURCES.json")
    active=set()
    for path in sorted((game/"results").glob("*/*/run.json")):
        arm,label=path.parent.parts[-2:]
        active.add((arm,label))
        run=read_json(path)
        case=game/"runs"/arm/label
        assert run["profile"]==expected["profile"] and run["elf"]==expected["builds"][arm]["elf"]
        assert run["disc"] in (expected["baseline"]["sha256"],expected["disc"]["sha256"])
        if label!="disc":
            assert arm in ("CX","C16") and not int(run["config"].split()[-1])
            for key in ("H6.bin","H16.bin"):
                with gzip.open(path.parent/(key+".gz"),"rb") as f:assert digest_stream(f)==sha(case/"elf"/key)
        for rel in (cfg,"emulog.txt","elf/H6.cfg","stdout.txt"):
            if (case/rel).is_file():yield f"recovery/runs/{arm}/{label}/{rel}",case/rel
    assert len(active)==7 and ("minC","disc") in active
    for rel in (cfg,"emulog.txt"):
        yield "recovery/pad-standalone/"+rel,game/"pad-standalone"/rel
    for name in ("independent.log","controller-check.log"):yield "recovery/"+name,root/name


def current(work,recovery,publishing,docs):
    data=work/"results"
    verifyRoot=recovery/"odzysk"
    kit=OUT/"odtworzenie.zip"
    rebuild=read_json(verifyRoot/"rebuild16.json")
    assert rebuild["privateBundle"]==sha(kit)
    assert rebuild["standalone"]["disc"]==read_json(data/"dvd16.json")["sha256"]
    assert sha(OUT/"C16a.zip")==sha(verifyRoot/"C16a.zip")
    assert sha(verifyRoot/"rebuild16.json")==sha(data/"rebuild16.json")
    assert (data/"readable16.csv").is_file() and (data/"memory16.csv").is_file()
    assert len(list((data/"films16").glob("*.json")))==9
    assert sha(recovery/"python314.zip")==read_json(data/"modules16.json")["sha256"]
    yield "odtworzenie.zip",kit
    yield "python314.zip",recovery/"python314.zip"
    assert sha(recovery/"offline16.zip")==read_json(data/"offline16.json")["sha256"]
    yield "offline16.zip",recovery/"offline16.zip"
    independent=recovery/"bez-bazy"
    assert sha(data/"portable16.json")==sha(independent/"game/results/portable16.json")
    yield "recovery/portable-build.log",independent/"offline-build.log"
    yield "recovery/standalone-build.log",verifyRoot/"standalone-build.log"
    yield "C16a.zip",OUT/"C16a.zip"
    yield "recovery/receipts.zip",verifyRoot/"git-source.zip"
    yield "recovery/checkout.zip",publishing
    for name in ("all-builds.log","pad.log","rebuild16.json"):
        yield "recovery/"+name,verifyRoot/name
    for name in ("inputs.json","reproduction.json","gate.json"):
        yield "B15/"+name,GATE/name
    yield from folder(GATE/"replay/results","B15/results")
    yield from folder(verifyRoot/"game/results","recovery/results")
    yield from replay_members(verifyRoot)
    yield from folder(OUT/"media","media")
    yield from folder(docs,"reader")
    for p in (OUT.parent/"START_PL.md",OUT.parent/(TAG+"_instrukcja.md"),OUT.parent/(TAG+"_RAPORT_PL.md"),
              OUT.parent/(TAG+"_DVD.json"),OUT/(TAG+"_POKAZ.html"),OUT.parent/"ODTWORZENIE_PL.md"):
        yield p.name,p
    for path in OUT.parent.glob(TAG+"*.sha256"):
        if "ANALIZA" not in path.name:yield path.name,path
    for name,p in verified_members(work):yield "C16b/"+name,p


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--offline",type=Path)
    parser.add_argument("--research",type=Path)
    parser.add_argument("--checkout",type=Path)
    parser.add_argument("--reader",type=Path)
    parser.add_argument("--validate",type=Path)
    parser.add_argument("--recovery",type=Path,default=MAP.parent/"Etap16")
    args=parser.parse_args()
    if args.offline:offline(args.offline)
    if args.research:
        pack(OUT/"C16a.zip",pilot(args.research,args.recovery))
    if args.checkout:
        assert args.reader and args.reader.is_dir()
        pack(OUT.parent/(TAG+"_ANALIZA.zip"),current(WORK,args.recovery,args.checkout,args.reader))
    if args.validate:verify(args.validate)
