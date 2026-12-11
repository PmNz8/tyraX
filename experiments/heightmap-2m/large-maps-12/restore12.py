"""Save and restore each measured translation unit independently, with the original assertion paths."""
from lab12 import *
import zipfile,argparse
import restore10
from anchors11 import anchors
from build10 import OLD

def record():
    sources={};builds={};runs={}
    with zipfile.ZipFile(PREV/"results/source.zip") as basezip:
        for folder in sorted((WORK/"builds").iterdir()):
            arm=folder.name
            rec=load(folder/"build.json");src=WORK/"build"/arm/"src"
            assert digest(folder/"H6.elf")==rec["elf"]
            for name,h in rec["source"].items():
                path=h+"/"+name
                data=(src/name).read_bytes() if src.exists() else basezip.read(path)
                assert hashlib.sha256(data).hexdigest()==h
                sources[path]=data
            builds[arm]=dict(commit=rec["revision"],elf=rec["elf"],source=rec["source"],input=rec["input"],
                 receipt=digest(RESULTS/arm/"build.json"),layout=digest(RESULTS/arm/"map.json"),
                 config=rec["preamble"],logger=rec["logger"],links=rec.get("links",0),render=rec["render"])
    archive=RESULTS/"source.zip"
    with zipfile.ZipFile(archive,"w") as out:
        for name,data in sorted(sources.items()):out.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    for p in sorted(RESULTS.glob("*/*/run.json")):
        arm,label=p.parent.parts[-2:];meta=load(p)
        assert meta["elf"]==builds[arm]["elf"]
        runs[arm+"/"+label]=dict(elf=meta["elf"],iso=meta["disc"],config=meta["config"],profile=meta["profile"],
            raw={f.name:digest(f) for f in sorted(p.parent.iterdir()) if f.is_file()})
    manual=load(RESULTS/"interactive-disc/session.json")["run"]
    assert manual["elf"]==builds["play"]["elf"] and not manual["hostfs"]
    save(RESULTS/"SOURCES.json",dict(backup=REPORT_REV,stage11=BASE_REV,builds=builds,runs=runs,interactiveDVD=manual,
        archive=digest(archive),discs={"stage11":load((ROOT/"TyraX_H2_duze_mapy_etap11_DVD.iso").with_suffix(".json")),
               "candidate":load(WORK/"candidate.json")},inputs=load(RESULTS/"pin.json")))

def restore(arm,folder,source):
    index=load(source/"SOURCES.json");assert digest(source/"source.zip")==index["archive"]
    b=index["builds"][arm];rec=load(source/arm/"build.json")
    assert digest(source/arm/"build.json")==b["receipt"] and digest(source/arm/"map.json")==b["layout"]
    def payload(r):
        data=(OLD/"media/base.f32").read_bytes()+bytes(60)
        if r["render"]:
            media=Path(os.environ["H9_MEDIA"]);scene=(media/"scene.bin").read_bytes()
            anchor=(media/"anchor170.f32").read_bytes()
            assert hashlib.sha256(scene).hexdigest()==r["scene"] and hashlib.sha256(anchor).hexdigest()==r["anchors"]
            data+=scene+anchor
        assert hashlib.sha256(data).hexdigest()==r["input"]
        return data
    with zipfile.ZipFile(source/"source.zip") as z:
        for k,h in b["source"].items():assert hashlib.sha256(z.read(h+"/"+k)).hexdigest()==h
    restore10.R=source;restore10.payload=payload
    restore10.restore(arm,folder,index)
    shutil.copyfile(source/arm/"map.json",folder/"map.json")
    assert digest(folder/"H6.elf")==b["elf"]

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("arm");parser.add_argument("destination",type=Path,nargs="?");parser.add_argument("--source",type=Path,default=D/"results")
    args=parser.parse_args()
    if args.arm=="record":record()
    else:restore(args.arm,args.destination.resolve(),args.source.resolve())
