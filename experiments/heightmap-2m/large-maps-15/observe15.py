"""Independently score all cuts of short runs and the recorded long-route sampling windows."""
import os
import sqlite3
import sys
from lab15 import *
import qualify14 as q

def seed():
    dst=WORK/"ray-cache.sqlite"
    if not dst.exists():
        # The key includes pose, all active phases, target order, residency and the exact budget.
        # Both stages run the same independent reconstruction and decoded geometry oracle.
        with sqlite3.connect((OLD/"ray-cache.sqlite").as_uri()+"?mode=ro",uri=True) as src,sqlite3.connect(dst) as target:
            src.backup(target)
        save(RESULTS/"observer-seed15.json",dict(source=digest(OLD/"ray-cache.sqlite"),key="qualify14.geometry_key",parent=HEAD14))
def eligible():
    out=[]
    for arm in RESULTS.iterdir():
        if not (WORK/"builds"/arm.name).exists():continue
        for file in arm.glob("*/summary.json"):
            name=file.parent.name
            if (not (file.parent/"host.json").exists() or not (file.parent/"H6.bin.gz").exists()
                or "-film_" in name or name=="disc" or arm.name.startswith(("prof","min","bare"))
                or arm.name.startswith("gs") and not (arm.name=="gsHostB" and "-d1-" in name)):continue
            if not all((RESULTS/k/arm.name/(name+".json")).exists() for k in ("timing14","stream13","quality13")):
                out.append((arm.name,name))
    return sorted(out,key=lambda item:("interiorband" not in item[1],item[1],item[0]))
if __name__=="__main__":
    seed();q.eligible=eligible;q.main("--watch" in sys.argv,int(os.environ.get("H15_WORKERS","3")))
