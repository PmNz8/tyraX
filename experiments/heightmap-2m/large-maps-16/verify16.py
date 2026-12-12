"""Audit recovered programs, disc sectors, optical PAD feedback and native frame receipts."""
from collections import Counter
import argparse
import re
import sys
import zipfile
import shutil
from paths16 import *


def builds(root,kit,revision):
    work=root/"game"
    pkg=read_json(root/"bundle/PACKAGE16.json")
    source=root/"receipts"
    idx=read_json(source/"SOURCES.json")
    rebuilt=read_json(work/"results/rebuilt-all.json")
    assert idx["commit"]==pkg["release"]==rebuilt["source"]
    assert idx["archive"]==pkg["archive"]==rebuilt["archive"]
    assert rebuilt["package"]==sha(root/"bundle/PACKAGE16.json")
    assert set(idx["release"])==set(rebuilt["regenerated"])
    assert rebuilt["programs"]=={a:r["elf"] for a,r in idx["builds"].items()}
    assert idx["disc"]["sha256"]==rebuilt["disc"]==sha(work/"candidate.iso")
    assert idx["baseline"]["sha256"]==rebuilt["baseline"]==sha(work/"baseline.iso")
    for key in ("master","pages"):
        assert pkg["external"][key]==idx["inputs"][key]
    assert not any(name.lower().endswith((".rom",".bios",".ps2",".iso",".mcd")) for name in pkg["files"])
    with zipfile.ZipFile(kit) as z:
        assert z.testzip() is None and json.loads(z.read("PACKAGE16.json"))==pkg
    for a,r in idx["builds"].items():
        folder=work/"builds"/a
        for key,name in (("elf","H6.elf"),("receipt","build.json"),("layout","map.json"),("input","input.bin")):
            assert sha(folder/name)==r[key]
    destination=work/"results/foundation16.json"
    assert read_json(source/"foundation16.json")==read_json(destination)
    return dict(revision=revision,source=idx["commit"],base=idx["base"],control=idx["control"],
                publicReceipts=sha(source/"SOURCES.json"),unitArchive=idx["archive"],
                privateBundle=sha(kit),bundleBytes=kit.stat().st_size,
                checkedFiles=len(pkg["files"]),profile=pkg["emulation"]["profile"],receipt=rebuilt)


def controller(work,record):
    root=work/"results"
    proof=read_json(root/"standalone16.json")
    info=read_json(root/"minC/disc/run.json")
    data=read_json(root/"controller16.json")
    assert proof["elf"]==record["receipt"]["programs"]["minC"]==info["elf"]==data["elf"]
    assert proof["profile"]==record["profile"]==info["profile"]==data["profile"]
    assert proof["disc"]==record["receipt"]["disc"]==info["disc"]==data["disc"]
    assert not data["hostfs"] and not data["override"] and not info["hostfs"] and not info["pine"]
    assert data["complete"] and "-elf" not in data["command"] and "-elf" not in info["flags"]
    samples=data["samples"]
    holds=Counter();mismatch=[];rejected=[]
    for i,r in enumerate(samples):
        if i<2 or samples[i-2]["intended"]!=r["intended"] or not r["ok"] or r["panel"]:continue
        axis=r["axes"];keys=set(r["intended"]);req=[v for v in ("W","A","S","D") if v in keys]
        if len(req)!=1:continue
        good={"W":axis[1]<104,"A":axis[0]<104,"S":axis[1]>152,"D":axis[0]>152}[req[0]]
        holds[req[0]]+=1
        if not good:mismatch.append(r["k"])
        if good and not r["moved"]:rejected.append([r["k"],r["reason"],r["asked"]])
    assert sum(holds.values()) and len(samples)>=100
    proof.update(stableSamples=holds,rawMismatch=mismatch,rejected=rejected,edges=len(data["allEdges"]),
                 count=len(samples),bootLog=sha(root/"minC/disc/guest.txt"),
                 nativeShots=sha(root/"native/captures.json"))
    return proof


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("kit",type=Path)
    parser.add_argument("--public",required=True)
    parser.add_argument("--controller",action="store_true")
    args=parser.parse_args()
    res=builds(args.root,args.kit,args.public)
    if args.controller:res.update(standalone=controller(args.root/"game",res))
    save_json(args.root/"rebuild16.json",res)
    print("Verified",len(res["receipt"]["programs"]),"programs",res["receipt"]["disc"],
          res.get("standalone",{}).get("steps"),flush=True)
