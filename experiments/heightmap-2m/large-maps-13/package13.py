"""Preserve each measured build and assemble the private source/asset kit and optical evidence."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import zipfile
from lab13 import *
import pack12

TAG="TyraX_H2_duze_mapy_etap13"
OUT=Path(os.environ.get("H13_OUT",WORK.parent))
def encode(obj):return (json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False)+"\n").encode()
def zwrite(z,name,data,store=False):
    mode=zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED
    z.writestr(zipfile.ZipInfo(name),data,compress_type=mode,compresslevel=None if store else 4)

def record():
    sources={};builds={};runs={}
    with zipfile.ZipFile(BASE/"results/source.zip") as basezip:
        for folder in sorted((WORK/"builds").iterdir()):
            if not (folder/"build.json").is_file():continue
            arm=folder.name;rec=load(folder/"build.json")
            src=WORK/"build"/arm/"src"
            assert digest(folder/"H6.elf")==rec["elf"]
            lab.keep(arm)
            for name,h in rec["source"].items():
                key=h+"/"+name
                data=(src/name).read_bytes() if src.is_dir() else basezip.read(key)
                assert hashlib.sha256(data).hexdigest()==h
                sources[key]=data
            builds[arm]=dict(commit=rec["revision"],elf=rec["elf"],source=rec["source"],input=rec["input"],
                receipt=digest(folder/"build.json"),layout=digest(folder/"map.json"),config=rec["preamble"],
                logger=rec["logger"],render=rec["render"],strategy=rec.get("edgeStrategy"))
    archive=RESULTS/"source.zip"
    with zipfile.ZipFile(archive,"w") as z:
        for key,data in sorted(sources.items()):zwrite(z,key,data)
    for p in sorted(RESULTS.glob("*/*/run.json")):
        arm,label=p.parent.parts[-2:];meta=load(p)
        assert meta["elf"]==builds[arm]["elf"]
        runs[arm+"/"+label]=dict(elf=meta["elf"],iso=meta["disc"],config=meta["config"],profile=meta["profile"],
            receipt=digest(p),files={f.name:digest(f) for f in p.parent.iterdir() if f.is_file()})
    index=dict(stage=13,parent="98df5f06e35c9e58ebf3876200d0f8d8c644b681",archive=digest(archive),builds=builds,
        runs=runs,disc=load(WORK/"candidate.json"))
    save(RESULTS/"SOURCES.json",index)
    return index

def runtime():
    index=record();files={}
    def add(key,p):
        if key in files:
            assert digest(files[key])==digest(p),key
        else:files[key]=p
    pack12.runtime_members(add)
    for rel in ("B/build.json","terrain12/build.json","pin.json","source.zip","SOURCES.json"):
        add("large-maps-12/results/"+rel,BASE/"results"/rel)
    for p in D.iterdir():
        if p.is_file() and p.name!="RESULTS.md" and p.suffix in (".hpp",".cpp",".py",".json",".md"):
            add("large-maps-13/"+p.name,p)
    for n in ("source.zip","pin13.json"):add("large-maps-13/results/"+n,RESULTS/n)
    # This runtime is sealed before the campaign ends. Its manifest describes builds only.
    runtime_index=WORK/"runtime-index.json";runtime_index.write_bytes(encode(dict(index,runs={})))
    add("large-maps-13/results/SOURCES.json",runtime_index)
    for arm in index["builds"]:
        for n in ("build.json","map.json"):add("large-maps-13/results/"+arm+"/"+n,RESULTS/arm/n)
    add("candidate.json",WORK/"candidate.json")
    dst=WORK/"rebuild13.zip"
    hashes={}
    with zipfile.ZipFile(dst,"w") as z:
        for key,p in sorted(files.items()):
            data=p.read_bytes()
            hashes[key]=hashlib.sha256(data).hexdigest()
            zwrite(z,key,data)
        zwrite(z,"PACKAGE.json",encode(dict(files=hashes,elf=index["builds"]["play"]["elf"],disc=index["disc"]["sha256"])))
    print("Runtime archive",dst.stat().st_size,digest(dst),flush=True)

def unpack(src,dst):
    dst.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(src) as z:
        manifest=json.loads(z.read("PACKAGE.json"))
        for key,h in manifest["files"].items():
            target=(dst/key).resolve()
            assert target.is_relative_to(dst.resolve())
            data=z.read(key);assert hashlib.sha256(data).hexdigest()==h,key
            target.parent.mkdir(exist_ok=True,parents=True);target.write_bytes(data)
        (dst/"PACKAGE.json").write_bytes(z.read("PACKAGE.json"))
    print("Verified",len(manifest["files"]),"members",flush=True)

def copyfile(source,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists() or digest(dst)!=digest(source):shutil.copyfile(source,dst)
    assert digest(dst)==digest(source)

def release():
    for src,suffix in [(WORK/"builds/play/H6.elf","_PLAY.elf"),(WORK/"candidate.iso","_DVD.iso"),(WORK/"candidate.json","_DVD.json")]:
        dst=OUT/(TAG+suffix);copyfile(src,dst)
        if suffix!="_DVD.json":dst.with_suffix(dst.suffix+".sha256").write_text(digest(dst)+"  "+dst.name+"\n",encoding="ascii")
    copyfile(Path(os.environ["H2ROOT"])/(TAG+"_instrukcja.md"),OUT/(TAG+"_instrukcja.md"))

def evidence():
    index=record();release()
    files={"odtworzenie.zip":WORK/"rebuild13.zip"}
    for f in D.iterdir():
        if f.is_file() and f.suffix in (".md",".py",".hpp",".cpp",".json"):
            files["large-maps-13/"+f.name]=f
    for f in (D/"results").rglob("*"):
        if f.is_file():files["large-maps-13/"+f.relative_to(D).as_posix()]=f
    for f in RESULTS.rglob("*"):
        if f.is_file():files["results/"+f.relative_to(RESULTS).as_posix()]=f
    for f in OUT.iterdir():
        if f.is_file() and f.suffix not in (".zip",".iso") and "_ANALIZA" not in f.name:files["wydanie/"+f.name]=f
    for f in (OUT/(TAG+"_GS")).iterdir():
        if f.is_file():
            files["GS/"+f.name]=f
            files["wydanie/"+TAG+"_GS/"+f.name]=f
    dst=OUT/(TAG+"_ANALIZA.zip")
    hashes={}
    with zipfile.ZipFile(dst,"w",allowZip64=True) as z:
        for key,p in sorted(files.items()):
            hashes[key]=digest(p)
            precompressed=p.suffix.lower() in (".gz",".zip",".mp4",".png")
            info=zipfile.ZipInfo(key)
            info.compress_type=zipfile.ZIP_STORED if precompressed else zipfile.ZIP_DEFLATED
            with z.open(info,"w",force_zip64=p.stat().st_size>=2**31) as dest,p.open("rb") as source:
                shutil.copyfileobj(source,dest,4<<20)
        zwrite(z,"PACKAGE.json",encode(dict(files=hashes,stage=13,selected=index["builds"]["play"]["elf"],iso=index["disc"]["sha256"])))
    with zipfile.ZipFile(dst) as z:
        for name,h in hashes.items():
            with z.open(name) as stream:assert hashlib.file_digest(stream,"sha256").hexdigest()==h,name
    dst.with_suffix(".zip.sha256").write_text(digest(dst)+"  "+dst.name+"\n",encoding="ascii")
    print("Verified analysis archive",len(hashes),dst.stat().st_size,digest(dst),flush=True)

if __name__=="__main__":
    if sys.argv[1]=="unpack":unpack(Path(sys.argv[2]),Path(sys.argv[3]))
    else:{"runtime":runtime,"record":record,"release":release,"evidence":evidence}[sys.argv[1]]()
