"""Publish asset-free build recipes, paired measurements and the exact generated release patch."""
import difflib
import csv
from lab15 import *
from package13 import copyfile
import package15

def publish():
    index=package15.record()
    dst=D/"results";dst.mkdir(exist_ok=True)
    for name in ("pin15.json","SOURCES.json","source.zip","selection15.json","matched15.json","profile15.json","memory15.json",
        "vram15.json","qualification15.json","journeys15.json","gs15.json","schedule15.json","campaign15.json","populations15.csv",
        "rebuild15.json","hardest15.json","films15.json","slowturn15.json","threshold15-pitch55.json","pitch-sweep15.json","tuning15.json","verdict15.json",
        "scene15.json","controller-summary15.json","paired-interior15.json","observer-summary15.json","supply15.json","comparison15.json","summary-gs15.json","input-outcome15.json","state15.json","images15.json",
        "capture15.json","readback-controls15.json"):
        copyfile(RESULTS/name,dst/name)
    for a in index["builds"]:
        for name in ("build.json","map.json"):copyfile(RESULTS/a/name,dst/a/name)
    for directory in ("dense15","east14","fixed14","dragon14","motion","paired-motion15"):
        for p in (RESULTS/directory).rglob("*.json"):copyfile(p,dst/p.relative_to(RESULTS))
    for name in ("observations.json","selection15.json","SOURCES.json","source.zip","rebuild15.json"):
        copyfile(RESULTS/"screening15"/name,dst/"screening15"/name)
    baseSource=OLD/"build/finalPlay/src";target=WORK/"build/minB/src";patch=[]
    for f in sorted(load(WORK/"builds/minB/build.json")["source"]):
        a,b=((d/f).read_text().splitlines(keepends=True) for d in (baseSource,target))
        patch.extend(difflib.unified_diff(a,b,fromfile="a/"+f,tofile="b/"+f))
    (dst/"A14-to-B15.patch").write_text("".join(patch),encoding="utf-8",newline="\n")
    print("Public builds",len(index["builds"]),"runs",len(index["runs"]),flush=True)
if __name__=="__main__":publish()
