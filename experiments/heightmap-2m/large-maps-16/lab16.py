"""Serial nominal optical runs and the per-building companion log."""
import gzip
import shutil
import sys
import re
from paths16 import *
sys.path.insert(0,str(PARENT))
import lab15 as baseline
from lab15 import MS, GAME, NONE, read, np

ROUTES={"market":(59,360),"soar":(60,2130),"shuttle":(61,1310),"land":(62,1080),
        "reveal":(63,840),"swivel":(64,1000),"home":(76,320),"rock":(77,810),
        "bob":(78,810),"valley":(79,280),"dense":(80,780),"pan":(81,990),
        "fort":(82,1320),"walkway":(83,1340)}
for j,d in enumerate((1750,1500,1300,1100,950,800,600,400,250,150,80)):
    ROUTES[f"far{d}"]=(65+j,212)


def config(label,witness=False):
    first,*options=label.split("_")
    key=first.split("-")[0]
    if key not in ROUTES:
        return baseline.config(label,witness)
    route,n=ROUTES[key]
    short=re.search(r"-n([0-9]+)",first)
    if short:n=int(short[1])
    policy,chase,parts,*camera=options
    return " ".join(map(str,(route,7168,1,n,0,71 if witness else 0,chase,parts,policy,
                               camera[0] if camera else 0)))


baseline.base.old.cfg=config


def launch(arm,*labels):
    for label in labels:
        baseline.launch(arm,label)
        source=WORK/"runs"/arm/label
        dest=RESULTS/arm/label
        info=read_json(dest.parent/"build.json")
        if label!="disc" and info.get("settlements") and info["logger"] in (1,2):
            raw=(source/"elf/H16.bin").read_bytes()
            target=dest/"H16.bin.gz"
            if target.is_file():assert gzip.decompress(target.read_bytes())==raw
            else:write(target,gzip.compress(raw,compresslevel=5,mtime=0))
        logs=[s for s in (source/"emulog.txt").read_text(errors="replace").splitlines() if "H16 " in s]
        if logs:write(dest/"H16.log",("\n".join(logs)+"\n").encode())


if __name__=="__main__":
    for job in sys.argv[1:]:
        launch(*job.split(":"))
