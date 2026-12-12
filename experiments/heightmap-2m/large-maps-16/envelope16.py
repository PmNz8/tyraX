"""Exhaust camera cells against all permitted tiers. A failed bound is inconclusive."""
import subprocess
import sys
import math
from paths16 import *


def bound(limit=3136,policy="default",world=None):
    if world is None:world=read_json(RESULTS/"world.json")
    assets=read_json(RESULTS/"models.json")["assets"]
    fields=[f"{len(world['sites'])} {limit}"]
    for s in world["sites"]:
        # Start with a box strictly larger than the binary32 box in the library.
        center=[(a+b)*.5 for a,b in zip(s["low"],s["high"])]
        half=[(b-a)*.5+.03 for a,b in zip(s["low"],s["high"])]
        factor={"default":1,"rich":4/3,"lean":math.sqrt(.5)}[policy]
        outer=[s["near"]*1.1*factor,s["mid"]*1.1*factor,s["reach"]*1.05]
        assert all(r<l for r,l in zip(outer,outer[1:]))
        triangles=[level["triangles"] for level in assets[s["kind"]]["lod"]]
        assert triangles[0]>=triangles[1]>=triangles[2]>0
        assert all(abs(q-origin)+e+outer[2]+2<radius for q,origin,e,radius in
                   zip(center,[16384,0,16384],half,[32768,4096,32768]))
        fields.append(" ".join(map(str,center+half+[(d+.02)**2 for d in outer]+triangles)))
    path=WORK/"envelope16.exe"
    src=D/"envelope16.cpp"
    if not path.exists() or path.stat().st_mtime<src.stat().st_mtime:
        subprocess.run(["g++","-std=c++17","-O3","-ffp-contract=off",src,"-o",path],check=True)
    data="\n".join(fields)+"\n"
    report=json.loads(subprocess.check_output([path],input=data.encode()))
    report.update(policy=policy,input=hashlib.sha256(data.encode()).hexdigest(),library=world.get("library"))
    print(policy,report["limit"],report["closed"],report["cells"],report["upper"],report["sample"],report["pose"],flush=True)
    return report


if __name__=="__main__":
    for job in sys.argv[1:]:
        policy,limit=job.split(":")
        save_json(RESULTS/"envelope16"/f"{policy}-{limit}.json",bound(int(limit),policy))
