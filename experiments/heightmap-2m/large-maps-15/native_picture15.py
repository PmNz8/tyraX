"""Sample PCSX2's own GS output without enabling any guest-side framebuffer readback."""
import time
from pathlib import Path
import shutil
import psutil
from lab15 import *
from host12 import Keyboard
import guest6
from package13 import copyfile

def native(elf,work,disc,command,timeout):
    assert command.split()[-1]=="0"
    keys=Keyboard();edges=[];wall=time.time();begin=time.monotonic();ready=None;last=-1.;ticks=0;button=None
    def callback(proc,folder):
        nonlocal ready,last,ticks,button
        now=time.monotonic()
        if not keys.windows or not keys.api.IsWindow(keys.windows[0][0]):keys.windows=[w for w in keys.find(proc.pid) if "tyrax.elf" in w[2].lower()]
        if not keys.windows:return
        if ready is None:
            log=work/"emulog.txt"
            if not log.is_file() or "H9 view=" not in log.read_text(errors="replace"):return
            ready=now;last=now-1
        if button and now-button[0]>.065:
            hwnd=button[1];vk=0x77;sc=keys.api.MapVirtualKeyW(vk,0)
            ok=keys.api.PostMessageW(hwnd,0x101,vk,1|(sc<<16)|(3<<30))
            edges.append([now-begin,"F8-up",hwnd,bool(ok)]);button=None
        if now-last>=1.05 and ticks<36:
            hwnd=keys.windows[0][0];vk=0x77;sc=keys.api.MapVirtualKeyW(vk,0)
            ok=keys.api.PostMessageW(hwnd,0x100,vk,1|(sc<<16))
            edges.append([now-begin,"F8-down",hwnd,bool(ok)]);last=now;button=(now,hwnd);ticks+=1
    try:guest6.run(elf,work,disc,command,timeout=timeout,observe=callback)
    finally:
        save(work/"host.json",dict(start=wall,finish=time.time(),systemCpuPct=[],logical=psutil.cpu_count(),memoryAvailable=psutil.virtual_memory().available))
        save(work/"native-keys.json",dict(edges=edges,window=keys.windows,hostSeconds=time.monotonic()-begin,config=command))
def run():
    old=base.old.run
    try:
        base.old.run=native
        for arm,disc in (("minB",WORK/"candidate.iso"),("minA",Path(os.environ["H2ISO"]))):
            base.old.MEDIA=disc
            label="nw-40-display_10_1_3";launch(arm,label)
            folder=WORK/"runs"/arm/label;dst=RESULTS/"native-display15"/arm
            copyfile(folder/"native-keys.json",dst/"host-keys.json")
            for n in ("host.json","run.json"):copyfile(folder/n,dst/n)
            seen=sorted((folder/"data/PCSX2/Snapshots").rglob("*.png"),key=lambda p:p.stat().st_mtime_ns)
            if not seen:raise RuntimeError("PCSX2 native screenshot hotkey did not produce snapshots for "+arm)
            index=[]
            for j,p in enumerate(seen):
                name=f"capture-{j:02d}.png";copyfile(p,dst/name)
                index.append(dict(original=p.name,relative=name,sha=digest(p),saved=p.stat().st_mtime))
            save(dst/"images.json",index);print(arm,"native screenshots",len(index),flush=True)
    finally:base.old.run=old;base.old.MEDIA=Path(os.environ["H2ISO"])
if __name__=="__main__":
    while not (WORK/"clean-film15").exists():time.sleep(2)
    run()
