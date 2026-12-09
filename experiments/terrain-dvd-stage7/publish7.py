"""Verify the frozen design, actual libs and optical boots. Package redistributable evidence."""
import argparse
from collections import defaultdict
import hashlib
import itertools
from pathlib import Path
import os
import platform
import shutil
import sys
import zipfile
import PIL
import numpy as np
from all7 import design, REPLAY, FILMS, SCALE, R, P, RP, SAFE, LIMITED
from campaign import BASE, HERE, config, s6
from read7 import portable, unpack, surfaces, MS, quant
from audit7 import digest

HISTORY={
    "instrumentation":"0182bd43d12df590e6bd49bd77e369f59461871b",
    "renderer":"6cdf448526dc12871ab3f6192ab57a8d50a8b2e5",
    "planner":"a513853690e51422f0884467580453e1bfe04461",
    "integration":"3e78da7d90f09b9c25e38a2bf8ae44e52c9f52e6",
    "reducedCap":"dbe750b6dabba5cb1bfc67688fa678df917a56a6"
}
ARCHIVE="0bb209ca24bb5da8d49db2c3100f2b644c24d5671acd40ee7088f1a15073f934"


def archive(files,dest):
    with zipfile.ZipFile(dest,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        hashes=[]
        for name,path in sorted(files.items()):
            assert not path.is_symlink() and ".." not in name.split("/")
            assert path.suffix not in (".elf",".exe",".dll",".iso",".a",".o")
            hashes.append(portable.sha(path)+"  "+name+"\n")
            z.write(path,name)
        z.writestr("SHA256SUMS","".join(hashes))
    with zipfile.ZipFile(dest) as z:
        assert set(z.namelist())==set(files)|{"SHA256SUMS"}
        for row in z.read("SHA256SUMS").decode().splitlines():
            sha,name=row.split("  ",1)
            assert hashlib.sha256(z.read(name)).hexdigest()==sha
    print(dest.name,len(files),dest.stat().st_size,flush=True)


def sums(folder):
    files=sorted(p for p in folder.rglob("*") if p.is_file() and p!=folder/"SHA256SUMS")
    (folder/"SHA256SUMS").write_text("".join(portable.sha(p)+"  "+p.relative_to(folder).as_posix()+"\n" for p in files),newline="\n")


def check_case(work,label,prefix,files,kit):
    arm,route,mode,fields,number=label.split("-")
    dest=work/"runs"/label;case=dest/route
    path=case/"decoded"
    ident=portable.read(dest/"identity.json")
    receipt=portable.read(case/"guest/run.json")
    planned=config(route,mode,int(fields))
    if "P" in arm:planned["long"]=sum(1<<(int(x)-1) for x in arm.removesuffix("X").split("P")[1])
    assert ident["case"]==planned and portable.read(dest/"plan.json")==[planned]
    assert ident["label"]==label and ident["arm"]==arm and ident["boot"]==int(number)
    assert ident["base"]==BASE and ident["quiet"]==s6.QUIET and ident["controlELF"]==s6.CONTROLS["S5"]
    assert ident["kit"]==kit["archiveSHA256"] and ident["pcsx2"]==kit["pcsx2"]==receipt["pcsx2_sha256"]
    assert receipt["passed"] and receipt["pine_entry"]["matches_elf"] and not receipt["hostfs"]
    assert "--unlimited" in portable.read(case/"invocation.json")
    assert receipt["physical_drive"]=="unverified"
    settings=(case/"guest/settings.ini").read_text(encoding="utf-8-sig").splitlines()
    for setting in ["HostFs = false","Renderer = 13","EnablePINE = true","VsyncEnable = false"]:
        assert setting in settings
    def add(f,part="metadata"):
        files[part][prefix+"/"+f.relative_to(work).as_posix()]=f
    for name in ("identity.json","plan.json"):add(dest/name)
    for name in ("QTEST.CFG","STAGE2.CFG","invocation.json","guest/run.json","test.layout.json"):add(case/name)
    build=work/ident["build"]
    manifest=portable.read(build/"manifest.json");add(build/"manifest.json")
    assert ident["elf"]==receipt["embedded_elf"]["sha256"]==portable.sha(build/"bin/t2m.elf")==manifest["elf_sha256"]
    assert receipt["image_sha256"]==portable.sha(case/"test.iso")==portable.read(case/"test.layout.json")["sha256"]
    for k in ("QINDEX.BIN","QGEOM.BIN"):
        assert receipt["payloads"][k]["sha256"]==portable.sha(work/"inputs/R16"/k)
    lib=work/ident["archive"] if ident["archive"]!="quiet" else work/"inputs/quiet"
    assert portable.sha(lib/"libtyra.a")==manifest["stock_library_sha256"]==ident["linked"]
    link,=[c for c in manifest["commands"] if "-ltyra" in c]
    assert "-L"+lib.as_posix() in link and "-Wl,--wrap="+s6.FLIP in link
    if ident["archive"]!="quiet":
        library=portable.read(lib/"library.json");add(lib/"library.json")
        assert library["sha256"]==ident["linked"] and library["quiet"]==s6.QUIET
    else:assert ident["linked"]==s6.QUIET
    payload=case/"guest/payload.bin"
    assert receipt["payload_sha256"]==portable.sha(payload)
    bank="control" if arm.startswith("B") else "renderer" if arm in ("R123","R123X","R123L","R123LX") else "trials"
    add(payload,"raw-"+bank)
    for f in path.iterdir():
        if f.is_file():add(f,"series-"+bank if f.suffix==".gz" else "metadata")
    summary=portable.read(path/"summary.json")
    h=summary["header"]
    assert h["count"]==planned["frames"]==h["frameCount"] and h["lost"]==h["topError"]==0
    assert (h["probe"]>0)==(mode=="probe") and bool(h["noTerrain"])==(mode=="zero")
    assert (h["captures"]>0)==(mode=="film") and (h["ioBytes"]>0)==(mode=="resident")
    assert (path/"series.csv.gz").is_file() and (path/"memory.csv.gz").is_file()
    if mode=="probe":assert (path/"attribution.json").is_file() and (path/"scopes.csv.gz").is_file()
    record=dict(identity=ident,iso=receipt["image_sha256"],payload=receipt["payload_sha256"],
                iniSHA256=portable.sha(case/"guest/settings.ini"),camera=summary["camera"],frames=h["count"],
                sceneStartupMs=h["boot"]/MS,observerBytes=h["size"],wraps=h["wraps"],
                work=summary["times"]["work"],planner=summary["times"]["planner"],end=summary["times"]["end"],
                plannerGroups=summary["groups"],counts=summary["counts"],terrainUpdate=summary["times"]["terrainUpdate"],
                terrainAndEnd=summary["times"]["allWithEnd"],period=summary["times"]["period"],
                speed=summary.get("speed"),maxTriangles=summary["maxTriangles"],slip=summary["finalSlip"],
                turn=summary.get("turn"),publications=summary["publications"])
    if mode!="zero":
        d=portable.read(path/"delivery.json")
        checks=portable.read(path/"checks.json")
        assert (path/"episodes.csv.gz").is_file()
        assert sum(d["held"][k] for k in ("onTime","late","expired","open"))==d["held"]["total"]
        assert portable.sha(work/d["target"])==d["sha"]
        add(work/d["target"],"metadata")
        record.update(held=d["held"],target=d["target"],warm=checks.get("warm"),proof=checks.get("proof"))
        if route=="T9":assert checks["fault"]["publicationsAfterReuse"]>0
    return record


def replay(work,fresh,main,short):
    def states(root):
        h,rows,m,e,raw=unpack(root/"runs"/REPLAY/"cold")
        cuts,draws,_=surfaces(h,rows,e)
        f=h["turn"]
        return rows,cuts,draws,[sorted(cuts[f].items()),sorted(draws[f].items()),*[rows[f][k] for k in ("hash","records","packages","triangles")]]
    a,c,d,s=states(work);b,u,v,t=states(fresh)
    assert main["camera"]==short["camera"] and main["target"]==short["target"]
    for k in ("kit","baseOverlay","overlay","quiet","linked","case","pcsx2"):
        assert main["identity"][k]==short["identity"][k]
    assert main["identity"]["linked"]!=s6.QUIET
    compressed=lambda seq:[k for k,g in itertools.groupby(tuple(sorted(x.items())) for x in seq)]
    match=dict(sameTurn=s==t,reference=digest(s),replay=digest(t),inputKit=True,camera=True,library=True,
               elf=main["identity"]["elf"]==short["identity"]["elf"],iso=main["iso"]==short["iso"],
               changedDrawFrames=sum(p!=q for p,q in zip(d,v,strict=True)),changedCutFrames=sum(p!=q for p,q in zip(c,u,strict=True)),
               orderedDraws=compressed(d)==compressed(v),orderedCuts=compressed(c)==compressed(u),
               sameHeld=main["held"]["onTime"]==short["held"]["onTime"])
    assert match["sameTurn"] and match["orderedCuts"]
    return match


def pooled(work,cases,arm):
    labels=[k for k in cases if k.split("-")[0]==arm and "-light-" in k and "-quick-" not in k]
    assert len(labels)==12
    data=[];deliveries=defaultdict(int)
    for k in labels:
        b=cases[k]
        _,rows,*_=unpack(work/"runs"/k/k.split("-")[1])
        data.extend((r["work"],r["planner"],r["period"],r["end"],r["terrain"]+r["warm"]+r["end"],r["warm"]) for r in rows[1:])
        for name,v in b["held"].items():
            if isinstance(v,int):deliveries[name]+=v
    a=np.asarray(data,dtype=float)/MS
    assert len(a)==64488
    times={name:quant(col) for name,col in zip(("work","planner","period","end","terrainAndEnd","warm"),a.T)}
    return dict(boots=labels,positions=len(a),times=times,counts={name:sum(cases[k]["counts"][name]["n"] for k in labels)
                for name in ("over10","overField","over15k","missed")},delivery=deliveries,
                onTimePercent=100*deliveries["onTime"]/deliveries["total"])


def run(work,fresh,dest):
    if dest.exists() and any(dest.iterdir()):raise ValueError("Choose an empty output directory")
    dest.mkdir(parents=True,exist_ok=True)
    kit=portable.read(portable.FIXTURES/"inputs.json")
    assert len(kit["files"])==137
    files=defaultdict(dict)
    sources={f.name:portable.sha(f) for f in HERE.iterdir() if f.suffix in (".inc",".py",".hpp")}
    tools={k:portable.sha(Path(os.environ[k])) for k in ("CXX","ZSTD_DLL","TYRAX_PCSX2")}
    tools.update(EE=kit["compiler"],python=platform.python_version(),pythonSHA=portable.sha(Path(sys.executable)),numpy=np.__version__,pillow=PIL.__version__)
    for root in (work,fresh):portable.verify_inputs(root/"inputs",kit["files"])
    cases={label:check_case(work,label,"primary",files,kit) for label in design()}
    short=check_case(fresh,REPLAY,"fresh",files,kit)
    match=replay(work,fresh,cases[REPLAY],short)
    for route in ["T1","T2","circuit","T320","T340","T9","cold","freeze","central","legacy","dwell"]:
        group=[b for b in cases.values() if b["identity"]["case"]["name"]==route]
        assert len({b["camera"] for b in group})==1
        assert len({b["target"] for b in group if "target" in b})==1
    quality=portable.read(work/"quality/quality.json")
    assert set(quality)==set(FILMS) and all(len(d)==7 for d in quality.values())
    for arm in SCALE:
        folder=work/"scale"/arm
        result=portable.read(folder/"scaling.json")
        assert len(result)==20 and all(r["frames"]==1280 and r["max"]["slots"]<=64 for r in result)
        for f in folder.iterdir():
            if f.suffix in (".png",".json",".gz",".cut"):files["validation"][f.relative_to(work).as_posix()]=f
    for name in ("quality","memory"):
        for f in (work/name).rglob("*"):
            if f.is_file():files["validation"][f.relative_to(work).as_posix()]=f
    for arm in ("B",R,LIMITED):
        for route,n in [("T1",3),("T2",3),("circuit",2)]:
            assert len(portable.read(work/"memory"/arm/route/"ledger.json"))==n
    for name in ("freeze.json","prepared.json"):files["validation"][name]=work/name
    files["metadata"]["inputs.json"]=portable.FIXTURES/"inputs.json"
    summary=dict(base=BASE,stage6ZipSHA256=ARCHIVE,commits=HISTORY,sources=sources,tools=tools,kit=kit["archiveSHA256"],
                 configuration=dict(softwareGS=13,HostFS=False,fields=1,targetTicks=4920115,slots=64,arena=3145728,
                                    triangleAdmission=15000,eyeFOV=60,viewport=[448,448],worldMetres=1024),
                 arms=dict(control="B",renderer=R,planner=P,combined=RP,followup=SAFE,finalist=LIMITED),
                 primaryCount=len(cases),cleanMatch=match,cleanBoot=short,
                 pooled={a:pooled(work,cases,a) for a in ("B",LIMITED)},primary=cases)
    portable.write(dest/"summary.json",summary)
    import tables7
    tables7.write(work,dest,summary)
    for arm in ("B",R,LIMITED):
        shutil.copyfile(work/f"quality/{arm}-1188.png",dest/f"{arm}-1188.png")
    for part,items in files.items():archive(items,dest/(part+".zip"))
    sums(dest)
    print("Verified",len(cases),"primary boots plus one clean replay",match)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("work","fresh","dest"):p.add_argument(k,type=Path)
    a=p.parse_args()
    run(a.work.resolve(),a.fresh.resolve(),a.dest.resolve())
