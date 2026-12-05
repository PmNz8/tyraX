"""Run one arm of the quiet comparison on optical media without HostFS."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["kit","repo","pack","elf","out","cache"]:p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--arm",choices=["A-quiet","Q4-quiet"],required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    plan=[dict(name=a.arm+"-pilot",frames=2010)]
    plan.extend(dict(name=f"{a.arm}-legacy-{i}",frames=9780) for i in range(1,4))
    plan.append(dict(name=a.arm+"-central",route=0,frames=0))
    path=a.out/(a.arm+"-plan.json")
    path.write_text(json.dumps(plan,indent=2)+"\n")
    subprocess.run([sys.executable,"-B",a.kit/"study/run_matrix.py","--kit",a.kit,"--repo",a.repo,
                    "--pack",a.pack,"--elf",a.elf,"--out",a.out/"runs","--plan",path,"--cache",a.cache],check=True)
