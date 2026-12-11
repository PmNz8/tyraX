"""Publish the compact, model-free evidence and verified production diff."""
import difflib
import json
from pathlib import Path
from zipfile import ZipFile
from package13 import *
from lab13 import *

def publish():
    target=D/"results";target.mkdir(exist_ok=True)
    for name in ("pin13.json","source.zip","SOURCES.json","edges.csv","hardest.json","pooled13.json","memory13.json",
        "qualification13.json","incident-index.json","historical13.json","extension13.json","endpoints.json","sampler13.json","empty13.json","replay13.json","east-return13.json","schedule13.json","entry-costs13.json","dragon13.json",
        "decision13.json","screen-east-012.json","screen-open-012.json","screen-open-3.json","screen-steep-4567.json","screen-open-48910.json","screen-holdout-11.json"):
        copyfile(RESULTS/name,target/name)
    for sub in ("matched13","ray-sources","quality13","films13","motion"):
        for path in (RESULTS/sub).rglob("*.json"):copyfile(path,target/path.relative_to(RESULTS))
    index=load(RESULTS/"SOURCES.json")
    for arm in index["builds"]:
        for name in ("build.json","map.json"):copyfile(RESULTS/arm/name,target/arm/name)
    for arm,label in [("A12","border-q_10_1_3"),("B13","border-qf_10_1_3"),("B13","long40-q1_10_1_3"),("B13","relocate_10_1_3")]:
        p=RESULTS/"stream13"/arm/(label+".json")
        copyfile(p,target/p.relative_to(RESULTS))
    with ZipFile(BASE/"results/source.zip") as a,ZipFile(RESULTS/"source.zip") as b:
        base=load(BASE/"results/B/build.json")["source"]
        candidate=index["builds"]["play"]["source"]
        diff=[]
        for name in ("picker.hpp","budget.hpp"):
            one=a.read(base[name]+"/"+name).decode().splitlines(keepends=True)
            two=b.read(candidate[name]+"/"+name).decode().splitlines(keepends=True)
            diff.extend(difflib.unified_diff(one,two,fromfile="A12/"+name,tofile="B13/"+name))
        (target/"runtime.diff").write_text("".join(diff),encoding="utf-8",newline="\n")
    for site in ("border",load(RESULTS/"hardest.json")["corner"]["name"]):
        copyfile(OUT/(TAG+"_GS")/(site+".png"),target/(site+"-gs.png"))
    print("Public evidence",sum(p.stat().st_size for p in target.rglob("*") if p.is_file()),flush=True)
if __name__=="__main__":publish()
