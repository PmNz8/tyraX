"""Rebuild the final scene and diagnostic binaries and boot the rebuilt ISO without HostFS."""
import subprocess
import time
from lab14 import *
import package14 as pkg
from package13 import unpack
ROOT=WORK/"fresh-final-kit"
FRESH=WORK/"fresh-final-run"
env=dict(os.environ,H2WORK=str(FRESH),H9_RESULTS=str(FRESH/"results"),H2HOST=str(ROOT/"host"),
         H9_MEDIA=str(ROOT/"media"),H2ISO=str(FRESH/"candidate.iso"),PYTHONDONTWRITEBYTECODE="1")

def call(*args):
    subprocess.run([sys.executable,"-B","-u",*map(str,args)],env=env,cwd=ROOT/"large-maps-14",check=True)

def prepare():
    if not (WORK/"rebuild-final14.zip").exists():pkg.runtime()
    if not ROOT.exists():unpack(WORK/"rebuild-final14.zip",ROOT)
    for recorded,arm in (("finalPlay","play"),("finalLive","live")):
        dst=FRESH/"builds"/arm
        if not (dst/"rebuilt.json").exists():call("../large-maps-12/restore12.py",recorded,dst,"--source","results")
        assert digest(dst/"H6.elf")==digest(WORK/"builds"/recorded/"H6.elf")
    image=FRESH/"candidate.iso"
    if not image.exists():call("../large-maps-6/disc6.py",env["H2SRC"],FRESH/"writer",FRESH/"builds/play/H6.elf",image)
    assert load(FRESH/"candidate.json")==load(WORK/"candidate-final.json")
    assert digest(image)==load(WORK/"candidate-final.json")["sha256"]
    print("Matched two ELF files and every byte of the final-stage DVD",flush=True)

def run():
    call("lab14.py","play:disc","live:nw-40-fresh_10_1_3")
    flight=FRESH/"results/optical-flight.json"
    if not flight.exists() or not load(flight)["complete"]:
        call("../large-maps-13/dvd13.py")
    ride=load(flight);boot=load(FRESH/"results/play/disc/run.json")
    assert ride["complete"] and not ride["hostfs"] and not boot["hostfs"]
    call("../large-maps-13/observe13.py","live:nw-40-fresh_10_1_3")
    quality=load(FRESH/"results/quality13/live/nw-40-fresh_10_1_3.json")
    for group in ("shown","last256"):assert quality["frames"][group]["failed"]==0
    data=dict(elf=digest(FRESH/"builds/play/H6.elf"),diagnostic=digest(FRESH/"builds/live/H6.elf"),
        disc=load(FRESH/"candidate.json"),profile=boot["profile"],nativeDVD=True,boot=boot,flight=ride,
        freshNW=quality["frames"]["shown"],last256=quality["frames"]["last256"],kit=digest(WORK/"rebuild-final14.zip"))
    basepath=RESULTS/"reproduction"
    for src in (FRESH/"results/play/disc",FRESH/"results/live/nw-40-fresh_10_1_3",FRESH/"results/quality13/live"):
        for p in src.iterdir():
            if p.is_file():pkg.copyfile(p,basepath/src.name/p.name)
    for p in FRESH.glob("optical-flight*/emulog.txt"):pkg.copyfile(p,basepath/p.parent.name/"emulog.txt")
    save(RESULTS/"replay14.json",data)
    print("Verified standalone DVD, normal pad and fresh NW",data["freshNW"],flush=True)
if __name__=="__main__":
    for job in sys.argv[1:]:{"prepare":prepare,"run":run}[job]()
