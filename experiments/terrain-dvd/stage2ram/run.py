"""Launch a cache study case from its exact Stage 2 DVD configuration."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import hashlib

def run(a):
    plan=json.loads(a.plan.read_text())
    for case in plan:
        out=a.out.resolve()/case["name"];out.mkdir(parents=True,exist_ok=True)
        if (out/"guest/cache-frames.csv.gz").exists():continue
        def call(*args):
            cmd=[sys.executable,"-B",*map(str,args)]
            with (out/"commands.log").open("a") as log:
                print(subprocess.list2cmdline(cmd),file=log,flush=True)
                subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
        stage=out/"STAGE2.CFG";cfg=out/"QTEST.CFG"
        stage.write_text(f'256 96 1 {case.get("route",1)} 1 {case.get("frames",2010)} {int(not case.get("paced",False))} {case.get("pose",-1)} -1 700 -1 -1 1 -1 0 0 2048\n')
        options=dict(profile=0,tri=15000,milliPx=2000,resident=0,noCull=0,delay=0,failEvery=0,diagnostics=0,long=0,speed=0,badCrc=-1,strip=0,stabilize=0,frontier=1,fixedCut=0)
        cfg.write_text(" ".join(str(case.get(k,v)) for k,v in options.items())+"\n")
        iso=out/"test.iso"; guest=out/"guest"
        call(Path(__file__).resolve().parents[1]/"stage2runtime/disc_cached.py","--kit",a.kit,"--repo",a.repo,"--elf",a.elf,"--assets",a.kit/"reference_native/game/measured","--index",a.pack/"QINDEX.BIN","--geometry",a.pack/"QGEOM.BIN","--output",iso,"--root-file",f"STAGE2.CFG={stage}","--root-file",f"QTEST.CFG={cfg}")
        call(a.kit/"disc/run_disc.py","--iso",iso,"--out",guest,"--host-tools",a.kit/"reference_native/repro","--cache",a.cache,"--mailbox","qcache_mailbox","--symbols",a.elf.with_suffix(".elf.sym"),"--verify-entry","--timeout",case.get("timeout",1000),"--max-bytes",16<<20,*([] if case.get("paced") else ["--unlimited"]))
        call(Path(__file__).with_name("decode.py"),a.kit,guest)
        print(case["name"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["kit","repo","pack","elf","out","cache","plan"]:p.add_argument("--"+key,type=Path,required=True)
    run(p.parse_args())
