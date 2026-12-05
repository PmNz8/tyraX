"""Collect compact visual receipts, raw lossless readbacks, scripts and exact diagnostic sources."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
import numpy as np
from PIL import Image


def dump(path,value):
    path.write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")


def main(args):
    root=args.visual; results=root/"results"; out=root/"delivery"
    out.mkdir(exist_ok=True)
    stats={}
    for pair in sorted(results.glob("*/comparison.json")):
        tag=pair.parent.name; dest=out/"cases"/tag; dest.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(pair,dest/pair.name)
        if (pair.parent/"coverage-overlay.png").exists():
            shutil.copyfile(pair.parent/"coverage-overlay.png",dest/"coverage-overlay.png")
        for mode in ("ON","OFF"):
            src=pair.parent/mode;target=dest/mode;target.mkdir(exist_ok=True)
            for f in ("frame.png","geometry.json","capture.layout.json","QPOSE.CFG","QTEST.CFG","STAGE2.CFG"):
                shutil.copyfile(src/f,target/f)
            for f in ("run.json","settings.ini"):shutil.copyfile(src/"run"/f,target/f)
            for f in ("payload.bin","emulog.txt"):
                with (src/"run"/f).open("rb") as a,(target/(f+".gz")).open("wb") as b:
                    with gzip.GzipFile(filename="",mode="wb",fileobj=b,mtime=0) as c:
                        shutil.copyfileobj(a,c)
        stats[tag]=json.loads(pair.read_text())
    assert len(stats)==10
    before=np.asarray(Image.open(results/"EDGE_COARSE/ON/frame.png"))
    after=np.asarray(Image.open(results/"EDGE_VISIBLE/ON/frame.png"))
    d=np.abs(after.astype(int)-before.astype(int))
    changed=(d!=0).any(axis=-1)
    pop=dict(changedPixels=int(changed.sum()),pixels=len(changed.ravel()),maxChannelDifference=int(d.max()),
             meanAbsoluteChannelDifference=float(d.mean()),changedGroundHueMaskPixels=int(
             np.count_nonzero((after[:,:,1]>after[:,:,2])!=(before[:,:,1]>before[:,:,2]))))
    Image.fromarray(np.uint8(np.minimum(d*4,255))).save(out/"edge-quartet-difference-x4.png")
    crop=Image.new("RGB",(448*3,448))
    for n,img in enumerate([before,after,np.uint8(np.minimum(d*4,255))]):
        crop.paste(Image.fromarray(img), (n*448,0))
    crop.save(out/"edge-quartet.png")
    dump(out/"pixel-results.json",dict(culling=stats,quartetChange=pop))
    shutil.copyfile(results/"coverage.json",out/"coverage.json")
    for f in ("README.md","visual_suite.py","qvisual.hpp","make_visual_overlay.py","coverage.py","collect.py",
              "eof_suite.py","make_eof_overlay.py","horizon.py"):
        shutil.copyfile(root/f,out/f)
    for f in ("manifest.json","build.log"):
        shutil.copyfile(root/"build2"/f,out/("diagnostic-build-"+f))
    with zipfile.ZipFile(out/"diagnostic-overlay.zip","w",zipfile.ZIP_DEFLATED) as z:
        for p in (root/"overlay2").glob("*"):
            if p.is_file() and p.suffix in (".hpp",".py",".cpp"):z.write(p,p.name)
    if (root/"eof/results.json").exists():
        eof=out/"eof";eof.mkdir(exist_ok=True)
        shutil.copyfile(root/"eof/results.json",eof/"results.json")
        for case in ("last-node","bad-crc","bad-catalog-magic","short-final-sector"):
            src=root/"eof"/case;dest=eof/case;dest.mkdir(exist_ok=True)
            for f in ("QTEST.CFG","layout.json"):shutil.copyfile(src/f,dest/f)
            for f in ("run.json","settings.ini"):shutil.copyfile(src/"run"/f,dest/f)
            if (src/"run/payload.bin").exists():shutil.copyfile(src/"run/payload.bin",dest/"payload.bin")
            with (dest/"emulog.txt.gz").open("wb") as stream:
                with gzip.GzipFile(filename="",mode="wb",fileobj=stream,mtime=0) as compressed:
                    compressed.write((src/"run/emulog.txt").read_bytes())
        shutil.copyfile(root/"build-eof/manifest.json",eof/"build-manifest.json")
        with zipfile.ZipFile(eof/"diagnostic-overlay.zip","w",zipfile.ZIP_DEFLATED) as z:
            for p in (root/"overlay-eof").glob("*"):
                if p.is_file() and p.suffix in (".hpp",".py",".cpp"):z.write(p,p.name)
    sums={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
          for p in sorted(out.rglob("*")) if p.is_file() and p.name!="sha256.json"}
    dump(out/"sha256.json",sums)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("visual",type=Path)
    main(p.parse_args())
