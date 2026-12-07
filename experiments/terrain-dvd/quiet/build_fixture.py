"""Rebuild the frozen s2/s2final project against the verified quiet StaPip."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import shutil
import sys

QUIET="174ad1161ec8916a67acb0c53cf701702682f55198fb6e84f1268cc6fc7a78d3"
STOCK="1643553c15feaa98dcf52b609065507518eb7946c0e9d75de3668ed65b2c0040"

def main(a):
    ee_runtime = os.environ.get("TYRAX_EE_RUNTIME")
    if ee_runtime:
        os.environ["PATH"] = ee_runtime + os.pathsep + os.environ.get("PATH", "")
    spec=importlib.util.spec_from_file_location("frozen_fixture_builder",a.kit/"buildkit/build_q.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.STOCK==STOCK
    digest=mod.sha(a.library)
    if digest!=QUIET:raise ValueError("unexpected quiet library SHA-256")
    mod.STOCK=QUIET
    a.unguarded_disc_control=False
    a.prove_base=False
    with tempfile.TemporaryDirectory() as temp:
        if a.native:
            # Keep the original native producer. Both arms share the same camera,
            # optical debugger guard, PINE mailbox and fixed light logger.
            overlay=Path(temp)/"overlay"
            overlay.mkdir()
            for f in ("disc_guard.py","qdvd_stats.hpp"):
                shutil.copyfile(a.src/f,overlay/f)
            shutil.copyfile(a.src/"overlay.py",overlay/"q4_overlay.py")
            shutil.copyfile(Path(__file__).with_name("native_overlay.py"),overlay/"overlay.py")
            a.src=overlay
        mod.build(a)
    report=a.out/"manifest.json"
    data=json.loads(report.read_text())
    data["quiet_library_sha256"]=data.pop("stock_library_sha256")
    data["reference_library_sha256"]=STOCK
    data["native_terrain"]=a.native
    report.write_text(json.dumps(data,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["kit","repo","library","out","src"]:p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--project",default="s2")
    p.add_argument("--native",action="store_true",help="Retain native A terrain and attach just the shared disc logger")
    p.add_argument("--ps2dev",type=Path,default=Path(os.environ.get("PS2DEV") or Path(os.environ["LOCALAPPDATA"])/"tyra-editor/toolchain/ps2dev"))
    main(p.parse_args())
