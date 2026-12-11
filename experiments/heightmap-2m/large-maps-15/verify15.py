"""Check decision numbers against raw qualification artifacts and the original budget table."""
from lab15 import *
from collections import Counter
import gzip
import json
import zipfile

def verify():
    res=load(RESULTS/"verdict15.json");q=res["quality"]
    manifest=load(WORK/"candidate.json");repro=load(RESULTS/"rebuild15.json")
    assert manifest["sha256"]==digest(OUT/(TAG+"_DVD.iso"))==repro["disc"]
    assert digest(OUT/(TAG+"_PLAY.elf"))==manifest["files"]["TYRAX.ELF"]["sha256"]==repro["play"]
    assert res["process"]["B15"]<=6340608 and res["terrainRAM"]["B15"]<=4499327 and res["VRAM"]<=2998272
    assert res["maxNodes"]<=192 and res["maxPages"]<=51 and res["maxTriangles"]<=7168
    for area in ("high","boundaries","east"):
        assert not q["B15/"+area]["geometry"]["failed"],area
    print("Boundary geometry and full M1",[(a,q[a+"/boundaries"]["geometry"]["worstPct"],q[a+"/boundaries"]["M1"]["passed"]) for a in ("A14","B15")])
    for s in CASES:
        data=load(RESULTS/"paired-motion15"/(s+".json"));a,b=[data["runs"][k] for k in data["arms"]]
        assert all(g[mode]["frames"] and g[mode]["rays"] for g in (a,b) for mode in ("wide","dense"))
    oracle=load(RESULTS/"observer-summary15.json");assert oracle["maxY"]<=.0001 and oracle["maxSeam"]<=.001 and oracle["witnessTriangles"]>0
    dragon=res["dragons"]["B15"];assert not dragon["all"]["offscreen"] and not dragon["all"]["below"] and dragon["walking"]["grounded"]==dragon["walking"]["poses"]
    for speed in (20,40):
        v=res["terrainNW"]["terrainB/"+str(speed)]
        assert v["visible"]["over"] and v["visible"]["over"]<res["terrainNW"]["terrainA/"+str(speed)]["visible"]["over"]
    j=load(RESULTS/"journeys15.json")
    for k,r in j.items():
        assert abs(r["distance"]-6464)<.02 and r["tail"][1]-r["tail"][0]==255 and r["tailQuality"]["passed"]+r["tailQuality"]["failed"]==256
        assert not r["terminal"]["missing"] and not r["terminal"]["inFlight"]
        if k.startswith("return"):assert r["rereads"] and r["examples"]
    s=load(RESULTS/"summary-gs15.json");assert len(s["cells"])==4 and all(c["starts"]==2 for c in s["cells"].values())
    c=load(RESULTS/"controller-summary15.json");assert c["complete"] and c["walkFly"]==[0,1] and c["groups"]["return"]["accepted"]>0
    ss=load(RESULTS/"schedule15.json");assert not ss["incomplete"] and not ss["overlaps"]
    nominal=load(RESULTS/"pin15.json")["profile"]
    assert all(v["profile"]==nominal for v in ss["runs"])
    released=load(D/"results/SOURCES.json");assert released["builds"]["minB"]["elf"]==repro["play"] and released["disc"]==manifest
    for arm,suffix in (("B15","_POMIAR.elf"),("filmB","_ZAPIS_GS.elf")):
        elf=OUT/(TAG+suffix);actual=digest(elf)
        assert actual==released["builds"][arm]["elf"]==elf.with_suffix(".elf.sha256").read_text().split()[0]
        if arm=="B15":assert actual==repro["diagnostic"]
    cap=load(D/"results/capture15.json")
    for x,count in ((cap["controls"]["nw-40-film_10_1_3_1006"],658),
                    (cap["controls"]["cornerband-film_10_1_3_1006"],71),(cap["interior"],190)):
        assert x["identical"]==x["pairs"]==count and x["moving"]>0
    for arm in ("minA","minB"):
        assert cap["native"][arm]["elf"]==released["builds"][arm]["elf"] and cap["native"][arm]["samples"]>0
    assert digest(D/"results/source.zip")==released["archive"]
    archive=OUT/(TAG+"_ANALIZA.zip")
    assert archive.with_suffix(".zip.sha256").read_text().split()[0]==digest(archive)
    with zipfile.ZipFile(archive) as z:
        names=set(z.namelist());assert {"PACKAGE.json","odtworzenie.zip","results/controller15.json","results/verdict15.json","results/summary-gs15.json","results/screening15/observations.json",
            "results/screening15/standalone/first-attempt/controller15.json","wydanie/"+TAG+"_RAPORT_PL.md","large-maps-15/RESULTS.md",
            "results/A14-to-B15.patch","results/capture15.json","wydanie/"+TAG+"_ZAPIS_GS.elf","wydanie/"+TAG+"_POMIAR.elf"}<=names
        assert all(not x.lower().endswith((".iso",".f32")) for x in names)
    print("Verified qualified release, independent rebuild, actual route and pressure populations, diagnostic matrix, input and package.")
if __name__=="__main__":verify()
