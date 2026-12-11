"""Seal the complete build lineage, portable runtime, private traces and optical deliverables."""
import difflib
import hashlib
import json
import subprocess
import sys
import zipfile
from lab14 import *
import package13 as predecessor
from package13 import encode,zwrite,copyfile

TAG="TyraX_H2_duze_mapy_etap14"
OUT=WORK.parent
ROOT=Path(os.environ["H2ROOT"])
PARENT="f2cb2ccb255dea3be03b9dcbaf32a60c6991e3f4"

def record():
    sources={};builds={};runs={}
    with zipfile.ZipFile(PREV/"results/source.zip") as oldzip:
        for folder in sorted((WORK/"builds").iterdir()):
            if not (folder/"build.json").exists():continue
            arm=folder.name;rec=load(folder/"build.json")
            assert digest(folder/"H6.elf")==rec["elf"]
            base.lab.keep(arm)
            for name,h in rec["source"].items():
                key=h+"/"+name;src=WORK/"build"/arm/"src"/name
                data=src.read_bytes() if src.exists() else oldzip.read(key)
                assert hashlib.sha256(data).hexdigest()==h
                sources[key]=data
            builds[arm]=dict(commit=rec["revision"],elf=rec["elf"],source=rec["source"],input=rec["input"],
                 receipt=digest(folder/"build.json"),layout=digest(folder/"map.json"),config=rec["preamble"],
                 logger=rec["logger"],render=rec["render"],budget=rec.get("budgetVariant",0),
                 dragon=rec.get("dragonFix",0),routes=rec.get("routes","archived"))
    with zipfile.ZipFile(RESULTS/"source.zip","w") as archive:
        for key,data in sorted(sources.items()):zwrite(archive,key,data)
    for p in sorted(RESULTS.glob("*/*/run.json")):
        arm,label=p.parent.parts[-2:]
        if arm not in builds:continue
        info=load(p)
        assert info["elf"]==builds[arm]["elf"]
        runs[arm+"/"+label]=dict(elf=info["elf"],iso=info["disc"],profile=info["profile"],config=info["config"],
            receipt=digest(p),files={f.name:digest(f) for f in p.parent.iterdir() if f.is_file()})
    index=dict(stage=14,parent=PARENT,archive=digest(RESULTS/"source.zip"),builds=builds,runs=runs,
        disc=load(WORK/"candidate-final.json"),interimDisc=load(WORK/"candidate.json"),
        selected="finalPlay",diagnostic="finalLive",inputs=load(RESULTS/"pin14.json"))
    save(RESULTS/"SOURCES.json",index)
    return index

def runtime():
    index=record();parent=ROOT/"Etap13/praca/rebuild13.zip"
    source_receipt=load(PREV/"results/replay13.json")
    assert digest(parent)==source_receipt["runtime"]
    dst=WORK/"rebuild-final14.zip";hashes={}
    with zipfile.ZipFile(parent) as old,zipfile.ZipFile(dst,"w") as out:
        previous=json.loads(old.read("PACKAGE.json"))
        def add(key,data):
            assert key not in hashes
            hashes[key]=hashlib.sha256(data).hexdigest();zwrite(out,key,data)
        for key,expected in previous["files"].items():
            if key=="candidate.json":continue
            data=old.read(key);assert hashlib.sha256(data).hexdigest()==expected;add(key,data)
        for p in D.iterdir():
            if p.is_file():add("large-maps-14/"+p.name,p.read_bytes())
        for arm in index["builds"]:
            for name in ("build.json","map.json"):
                add("large-maps-14/results/"+arm+"/"+name,(RESULTS/arm/name).read_bytes())
        add("large-maps-14/results/SOURCES.json",encode(dict(index,runs={})))
        add("large-maps-14/results/source.zip",(RESULTS/"source.zip").read_bytes())
        add("large-maps-14/results/pin14.json",(RESULTS/"pin14.json").read_bytes())
        add("candidate.json",(WORK/"candidate-final.json").read_bytes())
        zwrite(out,"PACKAGE.json",encode(dict(stage=14,files=hashes,elf=index["builds"]["finalPlay"]["elf"],disc=index["disc"]["sha256"])))
    print("Runtime archive",dst.stat().st_size,digest(dst),flush=True)

def release():
    for src,suffix in ((WORK/"candidate-final.iso","_DVD.iso"),(WORK/"candidate-final.json","_DVD.json"),
                       (WORK/"builds/finalPlay/H6.elf","_PLAY.elf"),(ROOT/(TAG+"_instrukcja.md"),"_instrukcja.md")):
        dest=OUT/(TAG+suffix);copyfile(src,dest)
        if dest.suffix in (".iso",".elf"):
            dest.with_suffix(dest.suffix+".sha256").write_text(digest(dest)+"  "+dest.name+"\n",encoding="ascii")

def evidence():
    index=record();release()
    files={"odtworzenie.zip":WORK/"rebuild-final14.zip"}
    for p in D.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts:files["large-maps-14/"+p.relative_to(D).as_posix()]=p
    for p in RESULTS.rglob("*"):
        if p.is_file():files["results/"+p.relative_to(RESULTS).as_posix()]=p
    for name in load(RESULTS/"schedule14.json")["incomplete"]:
        p=WORK/name
        if p.is_file():files["incomplete/"+p.relative_to(WORK).as_posix()]=p
    for p in OUT.iterdir():
        if p.is_file() and p.suffix not in (".iso",".zip") and "_ANALIZA" not in p.name:files["wydanie/"+p.name]=p
    for p in (OUT/(TAG+"_GS")).glob("*"):files["wydanie/"+TAG+"_GS/"+p.name]=p
    archive=OUT/(TAG+"_ANALIZA.zip");hashes={}
    with zipfile.ZipFile(archive,"w",allowZip64=True) as z:
        for key,p in sorted(files.items()):
            hashes[key]=digest(p)
            zipinfo=zipfile.ZipInfo(key)
            zipinfo.compress_type=zipfile.ZIP_STORED if p.suffix in (".gz",".zip",".mp4",".png") else zipfile.ZIP_DEFLATED
            with z.open(zipinfo,"w",force_zip64=p.stat().st_size>=2**31) as dest,p.open("rb") as src:
                shutil.copyfileobj(src,dest,4<<20)
        zwrite(z,"PACKAGE.json",encode(dict(stage=14,files=hashes,elf=index["builds"]["finalPlay"]["elf"],disc=index["disc"]["sha256"])))
    with zipfile.ZipFile(archive) as z:
        for key,h in hashes.items():
            with z.open(key) as stream:assert hashlib.file_digest(stream,"sha256").hexdigest()==h,key
    archive.with_suffix(".zip.sha256").write_text(digest(archive)+"  "+archive.name+"\n",encoding="ascii")
    print("Analysis ZIP",len(hashes),archive.stat().st_size,digest(archive),flush=True)
if __name__=="__main__":
    for job in sys.argv[1:]:{"record":record,"runtime":runtime,"release":release,"evidence":evidence}[job]()
