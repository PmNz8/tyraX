"""Stage 15 optical configuration and exact stage 14 release controls."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

D=Path(__file__).resolve().parent
PARENT=D.parent/"large-maps-14"
sys.path.insert(0,str(PARENT))
import lab14 as prior
from lab14 import WORK,RESULTS,MS,GAME,NONE,read,load,save,digest,np
from lab14 import base
TAG="TyraX_H2_duze_mapy_etap15"
FINAL_SELECTOR="pitch55"
OUT=WORK.parent
ROOT=Path(os.environ["H2ROOT"])
OLD=ROOT/"Etap14/praca"
CASES=dict(prior.CASES,**prior.EXTRA_CASES,reverseband=(55,1000),inlandarc=(56,1080),highorbit=(57,1150),highbank=(58,1040))
CONTROL={"A14":"finalLive","minA":"finalPlay","bareA":"finalBare","A14x":"finalX","proofA":"finalProof"}
HEAD14="ec969bd2ab136deafa4488b982b0f68a48a1c4c8"

def config(label,witness=False):
    first,*options=label.split("_")
    name=first.split("-")[0]
    if name not in CASES:
        command=prior.config(label,witness)
        if first=="long40-east" or first in ("long20-q1","long40-q1"):
            fields=command.split()
            fields[3]=str(int(fields[3])+600)
            return " ".join(fields)
        return command
    route,count=CASES[name]
    policy,chase,parts,*camera=options
    stride=197 if "-w197" in first else 71
    return " ".join(map(str,(route,7168,1,count,0,stride if witness else 0,chase,parts,policy,camera[0] if camera else 0)))
base.old.cfg=config

def launch(arm,*labels):
    import bootstrap15
    bootstrap15.launch(prior.launch,WORK,RESULTS,arm,labels)

def pin():
    index=load(PARENT/"results/SOURCES.json")
    inputs=load(PARENT/"results/pin14.json")
    assets={}
    for name in ("master","pages","anchor170","scene"):
        rec=inputs[name];p=Path(rec["path"])
        assert p.stat().st_size==rec["bytes"] and digest(p)==rec["sha256"]
        assets[name]=rec
    controls={}
    for arm,original in CONTROL.items():
        rec=index["builds"][original];out=WORK/"builds"/arm
        out.mkdir(parents=True,exist_ok=True)
        for file,key in (("H6.elf","elf"),("build.json","receipt"),("map.json","layout")):
            src=OLD/"builds"/original/file
            assert digest(src)==rec[key]
            if not (out/file).exists():shutil.copyfile(src,out/file)
            assert digest(out/file)==rec[key]
        base.lab.keep(arm)
        controls[arm]=dict(original=original,elf=rec["elf"],revision=rec["commit"],receipt=rec["receipt"])
    dvd=Path(os.environ["H2ISO"])
    manifest=load(dvd.with_suffix(".json"))
    assert digest(dvd)==manifest["sha256"]==index["disc"]["sha256"]
    assert manifest["files"]["PAGES.BIN"]["sha256"]==assets["pages"]["sha256"]
    save(RESULTS/"pin15.json",dict(parent=HEAD14,measured=controls["minA"]["revision"],assets=assets,controls=controls,
         disc=manifest,profile="28a11a48331ae8434bd8edbb5e1fe96f5a82ef07ad4d4b6391dd47d7aedc105b"))
    print("Verified stage 14 controls, original master, scene, pages and final DVD.",flush=True)
if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="pin":pin()
        else:launch(*job.split(":"))
