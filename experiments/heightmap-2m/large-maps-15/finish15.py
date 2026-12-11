"""Continue the serial campaign after the main paired optical controls have closed."""
import subprocess
import sys
import time
from lab15 import *
import matrix15
from package13 import copyfile

def controller():
    fresh=WORK/"fresh-run";kit=WORK/"fresh-kit"
    previous=RESULTS/"controller15.json"
    if previous.exists() and (RESULTS/"standalone/emulog.txt").exists():
        r=load(previous)
        assert r["disc"]==digest(fresh/"candidate.iso") and r["elf"]==digest(fresh/"builds/minB/H6.elf")
        if r["complete"]:return
    env=dict(os.environ,H2WORK=str(fresh),H9_RESULTS=str(fresh/"results"),H2HOST=str(kit/"host"),
             H9_MEDIA=str(kit/"media"),H2ISO=str(fresh/"candidate.iso"))
    subprocess.run([sys.executable,"-B",D/"input15.py"],env=env,cwd=D,check=True)
    rec=load(fresh/"results/controller15.json")
    save(RESULTS/"controller15.json",rec)
    copyfile(Path(rec["logPath"]),RESULTS/"standalone/emulog.txt")
    for p in (fresh/"results/minB/disc").iterdir():
        if p.is_file():copyfile(p,RESULTS/"standalone/boot"/p.name)

def journey():
    for g in ("gs","proof","long","memory","film"):matrix15.run(g)
def finish():
    start=time.monotonic()
    while not (RESULTS/"B15/blind-q1_10_1_3/host.json").exists():
        if time.monotonic()-start>7200:raise RuntimeError("The first campaign has not produced the blind flight receipt")
        time.sleep(3)
    print("Ordinary standalone PAD flight",flush=True);controller()
    print("Profiling",flush=True)
    for a in ("profA","profB"):launch(a,"nw-40-profile_10_1_0")
    for a in ("longA","longB"):launch(a,"speed40-stopoverhead_10_1_3")
    journey()
    import detail15
    detail15.acquire()
    (WORK/"optics-done").write_text("paired, standalone, crossover and films complete\n")
if __name__=="__main__":
    if len(sys.argv)>1:
        if sys.argv[1]=="controller":controller()
        else:journey()
    else:finish()
