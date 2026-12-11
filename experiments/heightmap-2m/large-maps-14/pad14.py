"""Re-deliver an ordinary held direction to the test's own Qt game window after a measured stall."""
from collections import deque
import re
import time
import psutil
from lab14 import *
from host12 import Keyboard
import replay14


def monitor(folder):
    folder=folder.resolve()
    data=folder/"data"
    release=(replay14.FRESH/"candidate.iso").resolve()
    root=(replay14.FRESH/"runs/play/pcsx2-runtime").resolve()
    log=folder/"emulog.txt"
    output=RESULTS/("pad-redelivery-"+folder.name+".json")
    recent=deque(maxlen=5)
    pulses=[]
    def address(proc):
        cmd=proc.info["cmdline"] or []
        if proc.info["name"].lower()!="pcsx2-qt.exe" or not proc.info["exe"]:return False
        return (Path(proc.info["exe"]).resolve().is_relative_to(root) and "-datapath" in cmd and
                Path(cmd[cmd.index("-datapath")+1]).resolve()==data and Path(cmd[-1]).resolve()==release)
    matches=[p for p in psutil.process_iter(["name","exe","cmdline"]) if address(p)]
    if not matches:return
    assert len(matches)==1
    proc=matches[0]
    keyboard=Keyboard()
    keyboard.windows=[w for w in keyboard.find(proc.pid) if "tyrax.elf" in w[2].casefold()]
    if not keyboard.windows:return
    offset=0;fragment=b"";last_pulse=-1;parked=False
    while proc.is_running() and log.exists():
        with log.open("rb") as f:
            f.seek(offset);chunk=f.read();offset=f.tell()
        lines=(fragment+chunk).split(b"\n");fragment=lines.pop()
        for line in lines:
            m=re.search(rb"H6 play frame=(\d+) pad=1 pos=([-\d.]+),([-\d.]+)",line)
            if not m:continue
            k=int(m[1]);x=float(m[2]);z=float(m[3])
            if x>=32550:parked=True
            recent.append((k,x,z))
            if pulses and not pulses[-1].get("firstMovement") and (x,z)!=tuple(pulses[-1]["position"]):
                pulses[-1]["firstMovement"]=[k,x,z]
                save(output,dict(pulses=pulses))
        if (len(recent)==5 and not parked and len({(x,z) for _,x,z in recent})==1 and
                recent[-1][0]>=1200 and recent[-1][0]-last_pulse>=1500):
            k,x,z=recent[-1]
            if sum(p["position"]==[x,z] for p in pulses)>=3:
                print("Three deliveries without movement; stopping the host input monitor.",flush=True)
                return
            direction="A" if z>7650 else "W"
            keyboard.pressed={direction}
            keyboard.apply(proc.pid,k,False,None,set())
            time.sleep(.075)
            keyboard.apply(proc.pid,k,False,None,{direction})
            pulses.append(dict(k=k,position=[x,z],direction=direction,wall=time.time(),window=keyboard.windows[0][2],edges=keyboard.edges[-2:]))
            save(output,dict(pulses=pulses))
            print("Re-delivered",direction,"at",k,x,z,flush=True)
            last_pulse=k
        time.sleep(.20)
    if pulses:save(output,dict(pulses=pulses))


if __name__=="__main__":
    monitor(replay14.FRESH/("optical-flight" if len(sys.argv)==1 else sys.argv[1]))
