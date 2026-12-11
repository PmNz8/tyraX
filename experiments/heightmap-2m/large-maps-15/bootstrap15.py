"""Retain failed pre-ELF startups and retry them on the same nominal profile."""
import json
from pathlib import Path
import shutil
import threading
import time
import psutil

def before_guest(folder):
    log=folder/"emulog.txt"
    if not log.is_file() or (folder/"elf/H6.bin").exists():return False
    data=log.read_text(errors="replace")
    return "ELF Loading:" not in data and "H6 boot route=" not in data and data.rfind("(VMManager) Pausing...")>data.rfind("(VMManager) Resuming...")

def preserve(work,results,arm,label):
    source=(work/"runs"/arm/label).resolve();root=(work/"runs").resolve()
    assert source.is_relative_to(root) and before_guest(source)
    identifier=arm+"-"+label+"-"+str(time.time_ns())
    backup=(work/"interrupted"/identifier).resolve()
    assert backup.is_relative_to((work/"interrupted").resolve()) and not backup.exists()
    backup.parent.mkdir(exist_ok=True,parents=True);source.rename(backup)
    dest=results/"interrupted15"/identifier;dest.mkdir(exist_ok=False,parents=True)
    for name in ("run.json","host.json","threads.json.gz","emulog.txt"):
        if (backup/name).is_file():shutil.copyfile(backup/name,dest/name)
    receipt=json.loads((backup/"run.json").read_text())
    reason=dict(stage="before first guest boot or trace",gameSamples=0,arm=arm,label=label,
        cause="VMManager explicitly paused during initialization before loading the ELF and remained idle.",
        action="Repeated the same independent executable, image, configuration and nominal profile.",elf=receipt["elf"],dvd=receipt["disc"],profile=receipt["profile"])
    (dest/"reason.json").write_text(json.dumps(reason,indent=2)+"\n",encoding="utf-8")

def watch(folder,stop):
    if stop.wait(38):return
    log=(folder/"emulog.txt").resolve()
    if not before_guest(folder):return
    for p in psutil.Process().children(recursive=True):
        try:
            if p.name().lower()!="pcsx2-qt.exe":continue
            args=p.cmdline()
            if "-logfile" not in args or Path(args[args.index("-logfile")+1]).resolve()!=log:continue
            if before_guest(folder):p.terminate()
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass

def launch(runner,work,results,arm,labels):
    for label in labels:
        folder=work/"runs"/arm/label
        if (results/arm/label/"host.json").is_file():runner(arm,label);continue
        for attempt in range(3):
            stop=threading.Event();guard=threading.Thread(target=watch,args=(folder,stop),daemon=True);guard.start()
            try:
                runner(arm,label);break
            except RuntimeError:
                if not before_guest(folder) or attempt==2:raise
                preserve(work,results,arm,label)
            finally:stop.set();guard.join()
