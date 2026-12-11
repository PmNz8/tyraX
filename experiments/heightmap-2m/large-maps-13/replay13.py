"""Independently restore both the minimal DVD and the optical observation of its east border."""
import os
from pathlib import Path
import subprocess
import sys
import time
from lab13 import *
import package13

root=WORK/"replay-kit"
work=WORK/"replay-run"
env=dict(os.environ,H2WORK=str(work),H9_RESULTS=str(work/"results"),H2HOST=str(root/"host"),
    H9_MEDIA=str(root/"media"),H2ISO=str(work/"candidate.iso"),PYTHONDONTWRITEBYTECODE="1")

def call(*args):
    subprocess.run([sys.executable,"-B","-u",*map(str,args)],env=env,cwd=root/"large-maps-13",check=True)

def prepare():
    if not (WORK/"rebuild13.zip").exists():package13.runtime()
    if not root.exists():package13.unpack(WORK/"rebuild13.zip",root)
    for arm in ("play","B13"):
        folder=work/"builds"/arm
        if not (folder/"rebuilt.json").exists():
            call("../large-maps-12/restore12.py",arm,folder,"--source","results")
        assert digest(folder/"H6.elf")==digest(WORK/"builds"/arm/"H6.elf")
    if not (work/"candidate.json").is_file():
        call("../large-maps-6/disc6.py",env["H2SRC"],work/"writer",work/"builds/play/H6.elf",work/"candidate.iso")
    assert load(work/"candidate.json")==load(WORK/"candidate.json")
    assert digest(work/"candidate.iso")==load(WORK/"candidate.json")["sha256"]
    print("Fresh optical image and two ELFs reproduced byte-for-byte",flush=True)

def run():
    call("lab13.py","play:disc","B13:border-qf_10_1_3")
    flight=work/"results/optical-flight.json"
    if not flight.exists() or not load(flight)["complete"]:
        launched=time.time()
        call("dvd13.py")
        ride=load(flight)
        if "start" not in ride:
            save(flight,dict(ride,start=launched,finish=time.time(),clockScope="entire input driver"))
    call("observe13.py","B13:border-qf_10_1_3")
    obs=load(work/"results/quality13/B13/border-qf_10_1_3.json")
    direct=load(work/"results/play/disc/run.json")
    ride=load(flight);assert ride["complete"] and not ride["hostfs"] and not direct["hostfs"]
    assert obs["frames"]["shown"]["failed"]==0 and obs["frames"]["last256"]["failed"]==0
    record=dict(runtime=digest(WORK/"rebuild13.zip"),elf=digest(work/"builds/play/H6.elf"),
        diagnostic=digest(work/"builds/B13/H6.elf"),disc=load(work/"candidate.json"),
        boot=direct,flight=ride,observer=obs["frames"]["shown"],nativeDVD=True)
    receipts=RESULTS/"reproduction"
    for label,relative in (("boot","play/disc"),("east","B13/border-qf_10_1_3")):
        for name in ("run.json","emulog.txt","H6.bin.gz","H6.done","host.json"):
            src=work/"results"/relative/name
            if not src.is_file():src=work/"runs"/relative/name
            if src.is_file():package13.copyfile(src,receipts/(label+"-"+name))
    attempt=ride.get("attempt",1)
    folder="optical-flight" if attempt==1 else f"optical-flight-{attempt}"
    package13.copyfile(work/folder/"emulog.txt",receipts/"controller-emulog.txt")
    save(RESULTS/"replay13.json",record)
    print("Fresh DVD east test",record["observer"],flush=True)

if __name__=="__main__":
    {"prepare":prepare,"run":run}[sys.argv[1]]()
