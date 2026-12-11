"""Fly the rebuilt, uninstrumented disc to the east boundary with normal mapped pad input."""
import configparser
import re
import shutil
import subprocess
import time
from lab13 import *
from host12 import Keyboard

def drive():
    boot=WORK/"runs/play/disc"
    record=load(boot/"run.json")
    assert not record["hostfs"] and "-elf" not in record["flags"]
    image=Path(os.environ["H2ISO"])
    assert digest(image)==record["disc"]
    test=WORK/"optical-flight"
    attempt=1
    while test.exists():
        attempt+=1
        test=WORK/f"optical-flight-{attempt}"
    test.mkdir(parents=True,exist_ok=False)
    data=test/"data"
    shutil.copytree(boot/"data",data)
    ini=data/"PCSX2/inis/PCSX2.ini"
    old_data=str(boot/"data")
    ini.write_text(ini.read_text(encoding="utf-8-sig").replace(old_data,str(data)),encoding="utf-8")
    cfg=configparser.ConfigParser(interpolation=None,strict=False)
    cfg.read(ini,encoding="utf-8-sig")
    assert not cfg.getboolean("EmuCore","HostFs") and not cfg.getboolean("EmuCore","EnablePINE")
    exe=next((boot.parent/"pcsx2-runtime").glob("*/pcsx2-qt.exe"))
    assert digest(exe)==record["application"]
    log=test/"emulog.txt"
    cmd=[str(exe),"-batch","-nogui","-nofullscreen","-datapath",str(data),"-logfile",str(log),"-fastboot","-unlimited",str(image)]
    keyboard=Keyboard();markers=[];stage="start";panel=True;pos=0;fragment=b"";stable=0;speed=20
    wall_start=time.time()
    start=time.monotonic();last_k=0;done=False;stage_at=0;seconds_per_frame=.004
    si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
    proc=subprocess.Popen(cmd,cwd=exe.parent,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,startupinfo=si)
    try:
        while proc.poll() is None and time.monotonic()-start<850 and not done:
            now=time.monotonic()
            if log.exists():
                with log.open("rb") as f:f.seek(pos);chunk=f.read();pos=f.tell()
                lines=(fragment+chunk).split(b"\n");fragment=lines.pop()
                for line in lines:
                    item=line.decode(errors="replace")
                    if "H9 reveal frame=" in item:panel=False
                    if "H9 clip=" in item and (profile:=re.search(r"speed=(\d+)",item)):speed=int(profile[1])
                    match=re.search(r"H6 play frame=(\d+) pad=(\d+) pos=([-\d.]+),([-\d.]+) pages=(\d+) active=(\d+) tri=(\d+) wait=(\d+)",item)
                    if not match:continue
                    k,pad,x,z,pages,n,tri,wait=map(float,match.groups())
                    if markers and k>markers[-1]["k"]:seconds_per_frame=max(.001,min(.030,(now-markers[-1]["wall"])/(k-markers[-1]["k"])))
                    markers.append(dict(k=int(k),pad=int(pad),x=x,z=z,pages=int(pages),nodes=int(n),tri=int(tri),wait=int(wait),stage=stage,wall=now))
                    last_k=int(k)
                    if stage=="north" and z<=7650:stage="east"
                    if stage=="east" and x>=32550:stage="turn";stage_at=now
                    if stage=="park":
                        stable+=1
                        if stable>=3:stage="return";stage_at=now
                    if stage=="return" and x<32480:done=True
            if panel:
                time.sleep(.015)
                continue
            if not keyboard.windows:
                keyboard.windows=[window for window in keyboard.find(proc.pid) if "tyrax.elf" in window[2].casefold()]
                if not keyboard.windows:
                    time.sleep(.015)
                    continue
            if stage=="start":keys={"J"};stage_at=now;stage="fast"
            elif stage=="fast":
                keys={"J"} if now-stage_at<.18 else set()
                if speed==40:stage="north"
                if now-stage_at>40:raise RuntimeError("The DVD did not acknowledge the speed change")
            elif stage=="north":keys={"A"}
            elif stage=="east":keys={"W"}
            elif stage=="turn":
                keys={"1","H"}
                if now-stage_at>=94*seconds_per_frame:stage="park"
            elif stage=="park":keys={"1"}
            else:keys={"1","S"}
            keyboard.apply(proc.pid,last_k,panel,None,keys)
            time.sleep(.015)
    finally:
        if proc.poll() is None:
            if keyboard.windows:keyboard.apply(proc.pid,last_k,False,None,set())
            proc.terminate();proc.wait(timeout=15)
        qualified=done and stable>=3 and any(m["stage"]=="park" and m["x"]>=32550 and abs(m["z"]-7488)<250 and m["tri"]>0 for m in markers)
        result=dict(complete=qualified,attempt=attempt,profile=record["profile"],disc=record["disc"],elf=record["elf"],hostfs=False,
            flags=record["flags"],markers=markers,keys=keyboard.edges,windows=keyboard.windows,wallSeconds=time.monotonic()-start,
            start=wall_start,finish=time.time())
        save(RESULTS/"optical-flight.json",result)
    assert qualified,markers[-4:]
    print("Verified optical controller flight",len(markers),markers[-1],flush=True)

if __name__=="__main__":drive()
