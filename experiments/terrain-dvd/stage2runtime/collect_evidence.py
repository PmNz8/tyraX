"""Collect verified run inputs, raw guest evidence and compact derived results."""
import argparse
import gzip
import json
import shutil
from pathlib import Path

def collect(source, target):
    target.mkdir(parents=True, exist_ok=True)
    for name in ("pilots.json","g1-pilots.json","all-cost.json","runs.json","secondary.json","frontier.json","frontier-plan.json",
                 "topology.txt","leases.txt","findings.md","lifetime.md","build2/manifest.json","build2/build.log"):
        src=source/name
        dst=target/name
        if src.is_file():
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dst)
    files=0
    for group in ("runs","secondary","eof","frontier"):
        for case in sorted((source/group).iterdir()):
            if case.is_file():
                if case.suffix==".json":shutil.copyfile(case,target/(group+"-"+case.name))
                continue
            for src in case.rglob("*"):
                if not src.is_file():continue
                suffix=src.suffix.lower()
                if suffix not in (".cfg",".ini",".json",".gz",".txt",".log") and src.name!="payload.bin":continue
                dst=target/src.relative_to(source)
                dst.parent.mkdir(parents=True,exist_ok=True)
                if src.name in ("payload.bin","emulog.txt"):
                    with src.open("rb") as inp,gzip.open(dst.with_suffix(dst.suffix+".gz"),"wb",compresslevel=5) as out:
                        shutil.copyfileobj(inp,out)
                else:
                    shutil.copyfile(src,dst)
                files+=1
    print(f"{files} case evidence files",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("runtime",type=Path);p.add_argument("delivery",type=Path)
    a=p.parse_args();collect(a.runtime,a.delivery)

