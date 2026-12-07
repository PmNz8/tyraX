"""Build, verify and boot one isolated optical disc for each requested fixture."""
import argparse
import hashlib
import importlib
import os
import json
import subprocess
import sys
from pathlib import Path

def run_cases(a):
    s=a.stage1.resolve()
    sys.path.insert(0,str(s/"disc"))
    writer=importlib.import_module("build_disc")
    a.out=a.out.resolve()
    temp=a.out/"writer";temp.mkdir(parents=True,exist_ok=True)
    exe=writer.compile_writer(a.repo,temp)
    writer.compile_writer=lambda *args:exe
    stocks=s/"reference_native"
    for case in json.loads(a.plan.read_text()):
        path=a.out/case["name"];path.mkdir(parents=True,exist_ok=True)
        elf=a.elf.resolve()
        profile=[case.get(k,default) for k,default in (
            ("profile",0),("cap",15000),("milliPx",2000),("resident",0),("noCull",0),
            ("delay",0),("fail",0),("rich",0),("long",0),("speed",0),("crc",-1),
            ("strip",a.strip),("persist",a.persist),("frontier",a.frontier),("fixed",0))]
        stage=[256,96,1,case.get("route",1),case.get("mode",1),case["frames"],int(not case.get("paced")),case.get("pose",-1),-1,700,-1,-1,1,-1,0,0,2048]
        conf={"QTEST.CFG":" ".join(map(str,profile)),"STAGE2.CFG":" ".join(map(str,stage))}
        if "poseWords" in case:conf["QPOSE.CFG"]="0 0 "+" ".join(f"{n:08x}" for n in case["poseWords"])
        roots=[]
        for name,val in conf.items():
            f=path/name
            if f.exists() and f.read_text().strip()!=val:raise ValueError(f"case changed: {f}")
            f.write_text(val+"\n")
            roots.append(name+"="+str(f))
        iso=path/"test.iso"
        guest=path/"guest"; payload=guest/"payload.bin"
        if not iso.is_file():
            writer.build(argparse.Namespace(repo=a.repo,elf=elf,assets=stocks/"game/measured",
                         index=a.pack/"QINDEX.BIN",geometry=a.pack/"QGEOM.BIN",output=iso,root_file=roots))
        if not payload.exists():
            mailbox="qfilm_mailbox" if case.get("film") else "qvisual_mailbox" if "poseWords" in case else "qdvd_mailbox"
            cmd=[sys.executable,"-B",str(s/"disc/run_disc.py"),"--iso",str(iso),"--out",str(guest),
                 "--host-tools",str(stocks/"repro"),"--cache",os.environ.get("TYRAX_DVD_RUNTIME",str(a.repo/"build-terrain-2m/emulator")),
                 "--mailbox",mailbox,"--symbols",str(elf.with_suffix(".elf.sym")),"--verify-entry",
                 "--max-bytes",str(18<<20),"--timeout","1400"]
            if not case.get("paced"):cmd.append("--unlimited")
            if "poseWords" in case or case.get("film"):cmd+=["--renderer","software"]
            (path/"invocation.json").write_text(json.dumps(cmd,indent=2))
            with (path/"console.log").open("a") as out:res=subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT)
            if res.returncode and not (payload.is_file() and (guest/"run.json").is_file()):res.check_returncode()
        receipt=json.loads((guest/"run.json").read_text())
        if not receipt["passed"]:raise ValueError(path)
        if receipt["embedded_elf"]["sha256"]!=hashlib.sha256(elf.read_bytes()).hexdigest():raise ValueError("wrong guest ELF")
        if receipt["image_sha256"]!=hashlib.sha256(iso.read_bytes()).hexdigest():raise ValueError("wrong ISO")
        if "poseWords" not in case and not case.get("film"):
            if not (guest/"frames.csv.gz").exists():
                import analyze_block_v1
                analyze_block_v1.analyze(payload)
        print(case["name"],receipt["embedded_elf"]["sha256"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("stage1","repo","pack","elf","out","plan"):p.add_argument("--"+n,type=Path,required=True)
    for n,d in (("strip",0),("persist",0),("frontier",1)):p.add_argument("--"+n,type=int,default=d)
    run_cases(p.parse_args())

