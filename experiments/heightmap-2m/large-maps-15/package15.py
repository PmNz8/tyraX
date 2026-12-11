"""Authenticated per-arm translation units, frozen runtime kit and original-media release."""
import hashlib
import json
import subprocess
import zipfile
from lab15 import *
from package13 import encode,zwrite,copyfile,unpack

def record(runs=True):
    blobs={};builds={};receipts={}
    with zipfile.ZipFile(PARENT/"results/source.zip") as old:
        for folder in sorted((WORK/"builds").glob("*/build.json")):
            arm=folder.parent.name;rec=load(folder)
            assert digest(folder.parent/"H6.elf")==rec["elf"]
            for name,h in rec["source"].items():
                key=h+"/"+name;src=WORK/"build"/arm/"src"/name
                data=src.read_bytes() if src.exists() else old.read(key)
                assert hashlib.sha256(data).hexdigest()==h
                blobs[key]=data
            builds[arm]=dict(commit=rec["revision"],elf=rec["elf"],source=rec["source"],input=rec["input"],
                 receipt=digest(folder),layout=digest(folder.parent/"map.json"),config=rec["preamble"],
                 logger=rec["logger"],render=rec["render"],options=rec.get("stage15",{"archived":CONTROL.get(arm)}))
    archive=RESULTS/"source.zip"
    with zipfile.ZipFile(archive,"w") as z:
        for key,data in sorted(blobs.items()):zwrite(z,key,data)
    if runs:
        for p in sorted(RESULTS.glob("*/*/run.json")):
            arm,l=p.parent.parts[-2:]
            if arm not in builds:continue
            u=load(p)
            assert u["elf"]==builds[arm]["elf"]
            receipts[arm+"/"+l]=dict(elf=u["elf"],disc=u["disc"],profile=u["profile"],config=u["config"],receipt=digest(p))
    index=dict(stage=15,parent=HEAD14,archive=digest(archive),builds=builds,runs=receipts,
               selected="minB",diagnostic="B15",disc=load(WORK/"candidate.json"),inputs=load(RESULTS/"pin15.json"))
    save(RESULTS/"SOURCES.json",index)
    return index

def master():
    if not (WORK/"candidate.iso").exists():
        subprocess.run([sys.executable,"-B",D.parent/"large-maps-6/disc6.py",os.environ["H2SRC"],WORK/"writer",
            WORK/"builds/minB/H6.elf",WORK/"candidate.iso"],check=True)
    actual=load(WORK/"candidate.json");old=load(RESULTS/"pin15.json")["disc"]
    assert digest(WORK/"candidate.iso")==actual["sha256"]
    assert set(actual["files"])==set(old["files"])
    for k in actual["files"].keys()-{"TYRAX.ELF"}:assert actual["files"][k]["sha256"]==old["files"][k]["sha256"]
    assert actual["files"]["TYRAX.ELF"]["sha256"]==digest(WORK/"builds/minB/H6.elf")

def runtime():
    index=record(False);parent=OLD/"rebuild-final14.zip"
    assert digest(parent)=="4222d42d378e4603b4820af7e6840247740aef3da5175901bf006b276464e17b"
    with zipfile.ZipFile(parent) as old,zipfile.ZipFile(WORK/"rebuild15.zip","w") as out:
        hashes={}
        def add(key,data):
            assert key not in hashes
            hashes[key]=hashlib.sha256(data).hexdigest();zwrite(out,key,data)
        previous=json.loads(old.read("PACKAGE.json"))
        for key,v in previous["files"].items():
            if key=="candidate.json":continue
            data=old.read(key);assert hashlib.sha256(data).hexdigest()==v;add(key,data)
        for p in D.iterdir():
            if p.is_file():add("large-maps-15/"+p.name,p.read_bytes())
        for arm in index["builds"]:
            for name in ("build.json","map.json"):add(f"large-maps-15/results/{arm}/{name}",(RESULTS/arm/name).read_bytes())
        for name in ("SOURCES.json","source.zip","pin15.json"):add("large-maps-15/results/"+name,(RESULTS/name).read_bytes())
        add("candidate.json",(WORK/"candidate.json").read_bytes())
        zwrite(out,"PACKAGE.json",encode(dict(stage=15,files=hashes,elf=index["builds"]["minB"]["elf"],disc=index["disc"]["sha256"])))
    print("Release kit",digest(WORK/"rebuild15.zip"),flush=True)

def reproduce():
    kit=WORK/"fresh-kit";fresh=WORK/"fresh-run"
    if not kit.exists():unpack(WORK/"rebuild15.zip",kit)
    env=dict(os.environ,H2WORK=str(fresh),H9_RESULTS=str(fresh/"results"),H2HOST=str(kit/"host"),H9_MEDIA=str(kit/"media"),H2ISO=str(fresh/"candidate.iso"))
    def call(*args):subprocess.run([sys.executable,"-B",*map(str,args)],env=env,cwd=kit/"large-maps-15",check=True)
    for arm in ("minB","B15"):
        dest=fresh/"builds"/arm
        if not (dest/"rebuilt.json").exists():call("../large-maps-12/restore12.py",arm,dest,"--source","results")
        assert digest(dest/"H6.elf")==digest(WORK/"builds"/arm/"H6.elf")
    iso=fresh/"candidate.iso"
    if not iso.exists():call("../large-maps-6/disc6.py",env["H2SRC"],fresh/"writer",fresh/"builds/minB/H6.elf",iso)
    assert load(fresh/"candidate.json")==load(WORK/"candidate.json") and digest(iso)==digest(WORK/"candidate.iso")
    save(RESULTS/"rebuild15.json",dict(kit=digest(WORK/"rebuild15.zip"),play=digest(fresh/"builds/minB/H6.elf"),
        diagnostic=digest(fresh/"builds/B15/H6.elf"),disc=digest(iso),master=load(RESULTS/"pin15.json")["assets"]["master"]["sha256"]))
    print("Independent rebuild verified",digest(iso),flush=True)

def release():
    for src,suffix in ((WORK/"candidate.iso","_DVD.iso"),(WORK/"candidate.json","_DVD.json"),
                       (WORK/"builds/minB/H6.elf","_PLAY.elf"),(WORK/"builds/B15/H6.elf","_POMIAR.elf"),(WORK/"builds/filmB/H6.elf","_ZAPIS_GS.elf"),
                       (ROOT/(TAG+"_instrukcja.md"),"_instrukcja.md")):
        dest=OUT/(TAG+suffix);copyfile(src,dest)
        if dest.suffix in (".iso",".elf"):dest.with_suffix(dest.suffix+".sha256").write_text(digest(dest)+"  "+dest.name+"\n",encoding="ascii")

def evidence():
    index=record();release()
    files={"odtworzenie.zip":WORK/"rebuild15.zip","results/A14-to-B15.patch":D/"results/A14-to-B15.patch"}
    for p in RESULTS.rglob("*"):
        if p.is_file():files["results/"+p.relative_to(RESULTS).as_posix()]=p
    for p in D.iterdir():
        if p.is_file():files["large-maps-15/"+p.name]=p
    for p in OUT.iterdir():
        if p.is_file() and p.suffix not in (".iso",".zip") and "_ANALIZA" not in p.name:files["wydanie/"+p.name]=p
    for p in (OUT/(TAG+"_GS")).glob("*"):files["wydanie/GS/"+p.name]=p
    archive=OUT/(TAG+"_ANALIZA.zip");hashes={}
    with zipfile.ZipFile(archive,"w",allowZip64=True) as z:
        for key,p in sorted(files.items()):
            hashes[key]=digest(p);i=zipfile.ZipInfo(key)
            i.compress_type=zipfile.ZIP_STORED if p.suffix in (".gz",".zip",".mp4",".png") else zipfile.ZIP_DEFLATED
            with z.open(i,"w",force_zip64=p.stat().st_size>=2**31) as dest,p.open("rb") as src:shutil.copyfileobj(src,dest,4<<20)
        zwrite(z,"PACKAGE.json",encode(dict(stage=15,files=hashes,elf=index["builds"]["minB"]["elf"],disc=index["disc"]["sha256"])))
    with zipfile.ZipFile(archive) as z:
        for key,h in hashes.items():
            with z.open(key) as f:assert hashlib.file_digest(f,"sha256").hexdigest()==h,key
    archive.with_suffix(".zip.sha256").write_text(digest(archive)+"  "+archive.name+"\n",encoding="ascii")
    print("Verified",len(hashes),"members",archive.stat().st_size,digest(archive),flush=True)
if __name__=="__main__":
    for job in sys.argv[1:]:{"master":master,"record":record,"runtime":runtime,"reproduce":reproduce,"release":release,"evidence":evidence}[job]()
