"""Disc-boot a normally controlled (no benchmark route) game and sample actual free RAM."""
import argparse, csv, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("kit","repo","pack","elf","out","cache"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    # A serial in SYSTEM.CNF lets PCSX2 create a save state for the IOP module inventory.
    wrapper=Path(__file__).resolve().parents[1]/"stage2runtime/disc_cached.py"
    named=a.out/"named_writer.py"
    text=wrapper.read_text().replace("import build_disc\n",'import importlib.util\nspec=importlib.util.spec_from_file_location("named_iso",a.kit/"controls/named_disc.py")\nbuild_disc=importlib.util.module_from_spec(spec);spec.loader.exec_module(build_disc)\n')
    named.write_text(text)
    cfg=a.out/"QTEST.CFG";cfg.write_text("0 15000 2000 0 0 0 0 0 0 0 -1 1 0 1 0\n")
    env=os.environ.copy();env["TYRAX_STAGE1"]=str(a.kit)
    env.setdefault("ZSTD_DLL",str(a.repo/".tyrax-tools/msys64/ucrt64/bin/libzstd.dll"))
    def call(*args):
        cmd=[sys.executable,"-B",*map(str,args)]
        with (a.out/"commands.log").open("a") as log:
            print(subprocess.list2cmdline(cmd),file=log,flush=True)
            subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT,env=env)
    iso=a.out/"headroom.iso"
    call(named,"--kit",a.kit,"--repo",a.repo,"--elf",a.elf,"--assets",a.kit/"reference_native/game/measured","--index",a.pack/"QINDEX.BIN","--geometry",a.pack/"QGEOM.BIN","--output",iso,"--root-file",f"QTEST.CFG={cfg}")
    call(a.kit/"disc/run_disc.py","--iso",iso,"--out",a.out/"guest","--host-tools",a.kit/"reference_native/repro","--cache",a.cache,"--symbols",a.elf.with_suffix(".elf.sym"),"--verify-entry","--control-test",Path(__file__).with_name("playable_probe.py"),"--unlimited","--timeout",400)
