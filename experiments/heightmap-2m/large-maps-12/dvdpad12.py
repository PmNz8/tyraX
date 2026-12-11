"""Exercise the actual route 0 DVD through the emulator keyboard mapping."""
from lab12 import *
from host12 import Keyboard
import guest6
import re,time
import psutil

def exercise():
    work=WORK/"runs/play/dvd-keyboard";out=RESULTS/"interactive-disc"
    assert not work.exists()
    keyboard=Keyboard();pos=0;partial=b"";cal=[];release=None;events=[]
    start=time.perf_counter();wall=time.time();last=-1;cpu=[]
    psutil.cpu_percent()
    def step(proc,folder):
        nonlocal pos,partial,release,last
        now=time.perf_counter()-start
        if len(cpu)<int(now):cpu.append(psutil.cpu_percent())
        log=work/"emulog.txt"
        if log.exists():
            with log.open("rb") as f:f.seek(pos);b=f.read();pos=f.tell()
            parts=(partial+b).split(b"\n");partial=parts.pop()
            for raw in parts:
                s=raw.decode(errors="replace").strip()
                ready=re.search(r"H9 reveal frame=(\d+)",s)
                frame=re.search(r"H6 play frame=(\d+)",s)
                if ready or frame:
                    k=int((ready or frame)[1]);cal.append([k,now,s])
                    if ready:release=k
                if "H9 clip=" in s:events.append(s)
        if cal:
            k0,t0,_=cal[-1];delta=.005
            if len(cal)>1 and k0!=cal[-2][0]:delta=max(.002,min(.025,(t0-cal[-2][1])/(k0-cal[-2][0])))
            k=k0+int((now-t0)/delta)
            if k>last:keyboard.apply(proc.pid,k,release is None,release);last=k
    guest6.run(WORK/"builds/play/H6.elf",work,old.MEDIA,"disc",observe=step,timeout=160)
    out.mkdir(parents=True,exist_ok=True)
    rec=load(work/"run.json");assert not rec["hostfs"] and "-elf" not in rec["flags"]
    save(out/"session.json",dict(run=rec,markers=cal,scene=events,windows=keyboard.windows,edges=keyboard.edges,
        host=dict(start=wall,finish=time.time(),systemCpuPct=cpu,logical=psutil.cpu_count(),memoryAvailable=psutil.virtual_memory().available)))
    lines=(work/"emulog.txt").read_text(errors="replace").splitlines()
    (out/"guest.txt").write_text("\n".join(s for s in lines if "H6 play" in s or "H9 " in s)+"\n",encoding="utf-8",newline="\n")
    print("DVD keyboard targets",keyboard.windows,"edges",len(keyboard.edges),cal[-2:],flush=True)
if __name__=="__main__":exercise()
