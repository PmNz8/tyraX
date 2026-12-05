"""Assemble the measured study, reproducible inputs and playable game into a verified compact ZIP."""
import argparse, gzip, hashlib, json, shutil, subprocess, sys
import os
from pathlib import Path
from verify_stage2 import main as verify
from compact import package

BASE="9f7143ffd26cc793e8d73ce6ef3caf21351dfef5"
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main(a):
    k=a.kit.resolve();d=a.out.resolve();src=k/"source";stage=a.repo/"build-terrain-quadtree-dvd"
    exp=src/"experiments/terrain-dvd"
    planned={};external={}
    def add(src,dest):
        src=Path(src)
        if not src.is_file():raise FileNotFoundError(src)
        if dest in planned and planned[dest]!=src:raise ValueError(dest)
        planned[dest]=src
    def tree(folder,target,omit=()):
        if not folder.is_dir():raise FileNotFoundError(folder)
        for p in sorted(folder.rglob("*")):
            if not p.is_file():continue
            rel=(Path(target)/p.relative_to(folder)).as_posix()
            if p.name.endswith(omit) or "__pycache__" in p.parts:
                if "__pycache__" not in p.parts:external[rel]=dict(bytes=p.stat().st_size,sha256=digest(p),local=str(p))
            else:add(p,rel)
    def single(root,names,group):
        for name in names:add(root/name,(Path(group)/name).as_posix())
    def run_group(root,target,rich=False):
        for run in sorted(path.parent.parent for path in root.glob("*/guest/pilot-summary.json")):
            name=(Path(target)/run.name).as_posix()
            single(run,["QTEST.CFG","STAGE2.CFG","test.layout.json","guest/frames.csv.gz","guest/pilot-summary.json","guest/run.json"],name)
            for x in ("guest/settings.ini","invocation.json","commands.log","console.log"):
                if (run/x).is_file():add(run/x,name+"/"+x)
            if (run/"derived").is_dir():tree(run/"derived",name+"/derived")
            if rich and (run/"guest/payload.bin").is_file():
                raw=run/"guest/payload.bin"; gz=k/"compressed"/target/run.name/"payload.bin.gz"
                gz.parent.mkdir(parents=True,exist_ok=True)
                with gz.open("wb") as file, gzip.GzipFile(filename="",mode="wb",mtime=0,fileobj=file,compresslevel=7) as out:out.write(raw.read_bytes())
                add(gz,name+"/guest/payload.bin.gz")
    tree(k/"quiet/delivery","quiet")
    tree(k/"offline-delivery","offline")
    tree(k/"runtime/delivery","runtime/pilots",(".sym",))
    tree(k/"ram/delivery","ram",(".sym",))
    tree(k/"visual/results","visual")
    tree(k/"stream","stream",(".partial",))
    single(k,["scaling.json"],"capacity")
    tree(k/"plans","plans")
    run_group(k/"finalist/primary","runtime/final-cold")
    run_group(k/"finalist/runs","runtime/final-diagnostics",rich=True)
    run_group(k/"study/runs","runtime/list-diagnostics",rich=True)
    run_group(k/"observer","runtime/observer")
    for p in (k/"finalist").glob("*.json"):add(p,"runtime/"+p.name)
    add(k/"observer/summary.json","runtime/observer-summary.json")
    add(k/"visual-build1/manifest.json","visual/ELF-build.json")
    add(k/"film-build/manifest.json","visual/flight/ELF-build.json")
    for folder in (k/"visual/cases",k/"visual/popping",k/"visual/low-clip",k/"film/runs"):
        for path in folder.glob("*/guest/run.json"):
            case=path.parent.parent;group="visual/receipts/"+case.name
            for name in ("QTEST.CFG","STAGE2.CFG","QPOSE.CFG","guest/run.json","guest/settings.ini","test.layout.json","invocation.json"):
                if (case/name).is_file():add(case/name,group+"/"+name)
    add(k/"runtime/build2/manifest.json","runtime/measurement-build.json")
    add(k/"runtime/build2/bin/t2m.elf","runtime/measurement.elf")
    add(k/"game/paced/build/manifest.json","game/ELF-build.json")
    add(k/"game/unpaced/build/manifest.json","game/control-unpaced/ELF-build.json")
    game=k/"game";single(game,["QTEST.CFG"],"game")
    add(k/"game/paced/build/bin/t2m.elf","game/Skalna-Dolina-etap2.elf")
    objcopy=Path(os.environ["LOCALAPPDATA"])/"tyra-editor/toolchain/ps2dev/ee/bin/mips64r5900el-ps2-elf-objcopy.exe"
    sys.path.insert(0,str(stage/"disc"))
    from disc_pine import elf_symbol
    for build,target in ((k/"runtime/build2","runtime/measurement.elf.sym"),
                         (k/"game/paced/build","game/Skalna-Dolina-etap2.elf.sym")):
        original=build/"bin/t2m.elf.sym";slim=k/"compact-symbols"/target
        slim.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run([objcopy,"--strip-debug",original,slim],check=True)
        for sym in ("qdvd_mailbox","terrainFlightSample"):
            assert elf_symbol(original.read_bytes(),sym)==elf_symbol(slim.read_bytes(),sym)
        add(slim,target)
    add(game/"paced/Skalna-Dolina-etap2.iso","game/Skalna-Dolina-etap2.iso")
    add(game/"paced/Skalna-Dolina-etap2.layout.json","game/Skalna-Dolina-etap2.layout.json")
    boot=json.loads((game/"paced/guest/run.json").read_bytes())
    assert boot["passed"] and boot["image_sha256"]==digest(game/"paced/Skalna-Dolina-etap2.iso")
    assert boot["embedded_elf"]["sha256"]==digest(game/"paced/build/bin/t2m.elf") and boot["pine_entry"]["matches_elf"]
    for mode in ("paced","unpaced"):
        single(game/mode,["guest/controls/flight.json","guest/run.json","guest/settings.ini","command.json"],"game/control-"+mode)
        for fail in sorted((game/mode).glob("failed-guest-*")):tree(fail,"game/control-"+mode+"/"+fail.name)
    single(k/"delivery",["report.md","repro.md"],"")
    add(k/"delivery/game.md","game/README.md")
    add(exp/"stage2study/verify_stage2.py","verify_stage2.py")
    add(exp/"stage2study/restore_fixtures.py","restore_fixtures.py")
    add(k/"reference/verified-inputs.json","reference/verified-inputs.json")
    add(stage/"reference_native/reference/contract.md","reference/contract.md")
    add(stage/"offline/receipts/embedded-A-grid.json","reference/embedded-A-grid.json")
    tree(k/"delivery/patches","patches")
    head=subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()
    for name in ("R16","R16-G1","R8"):
        for member in ("QINDEX.BIN","QGEOM.BIN"):
            p=k/"offline"/name/member
            external[f"generated/{name}/{member}"]=dict(bytes=p.stat().st_size,sha256=digest(p),local=str(p))
    for p in (k/"runtime/build2/bin/t2m.elf.sym", stage/"reference_native/game/measured/t2m.elf",
              stage/"reference_native/reference/scene/terrain-main.heights",a.repo/"TyraX_instrukcja_quadtree_etap2.md"):
        external[p.name]=dict(bytes=p.stat().st_size,sha256=digest(p),local=str(p))
    inputs={}
    for subdir in ("quiet","regular","stage2flight","stage2runtime","stage2ram","stage2study"):
        for p in sorted((exp/subdir).rglob("*")):
            if p.is_file() and p.suffix in (".py",".hpp",".inc",".cpp",".patch"):
                name=p.relative_to(src).as_posix()
                inputs[name]=subprocess.check_output(["git","-C",str(src),"show",head+":"+name])
                inputs[name]=hashlib.sha256(inputs[name]).hexdigest()
    d.mkdir(parents=True,exist_ok=True)
    unexpected={p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()}-set(planned)-{"manifest.json"}
    if unexpected:raise ValueError(f"Existing delivery includes unassigned paths: {sorted(unexpected)[:8]}")
    for path,s in sorted(planned.items()):
        dst=d/path;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(s,dst)
    entries={p:dict(bytes=s.stat().st_size,sha256=digest(s)) for p,s in sorted(planned.items())}
    (d/"manifest.json").write_text(json.dumps(dict(format=1,base=BASE,stage2=head,gitBlobContentSHA256=inputs,external=external,files=entries),indent=2)+"\n",encoding="utf-8")
    verify(d)
    package(d,a.archive,objcopy,elf_symbol)
    print(a.archive,a.archive.stat().st_size,digest(a.archive),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("kit","repo","out","archive"):p.add_argument("--"+n,type=Path,required=True)
    main(p.parse_args())

