"""Test the actual standalone disc with ordinary Qt keyboard edges and decoded PS2 PAD samples."""
import configparser
import ctypes
from ctypes import wintypes as wt
import json
import re
import shutil
import subprocess
import time
from lab15 import *
from host12 import Keyboard

class GuiInfo(ctypes.Structure):
    _fields_=[("cbSize",wt.DWORD),("flags",wt.DWORD)]+[(s,wt.HWND) for s in ("active","focus","capture","menu","move","caret")]+[("rect",wt.RECT)]

def focus(key,hwnd):
    api=key.api
    info=GuiInfo();info.cbSize=ctypes.sizeof(info)
    thread=api.GetWindowThreadProcessId(hwnd,None)
    api.GetGUIThreadInfo(thread,ctypes.byref(info))
    return dict(target=hwnd,foreground=int(api.GetForegroundWindow() or 0),active=int(info.active or 0),
                focus=int(info.focus or 0),minimized=bool(api.IsIconic(hwnd)),targetValid=bool(api.IsWindow(hwnd)))

def run():
    # The boot receipt and this second launch use the independently rebuilt ISO.
    launch("minB","disc")
    rec=load(RESULTS/"minB/disc/run.json")
    assert not rec["hostfs"] and "-elf" not in rec["flags"]
    image=Path(os.environ["H2ISO"]);assert digest(image)==rec["disc"]
    boot=WORK/"runs/minB/disc";t=WORK/"pad-standalone"
    if t.exists():t=WORK/("pad-standalone-"+str(time.time_ns()))
    data=t/"data";t.mkdir(parents=True)
    shutil.copytree(boot/"data",data)
    ini=data/"PCSX2/inis/PCSX2.ini"
    ini.write_text(ini.read_text(encoding="utf-8-sig").replace(str(boot/"data"),str(data)),encoding="utf-8")
    cfg=configparser.ConfigParser(interpolation=None,strict=False);cfg.read(ini,encoding="utf-8-sig")
    assert not cfg.getboolean("EmuCore","HostFs") and not cfg.getboolean("EmuCore","EnablePINE")
    exe=next((boot.parent/"pcsx2-runtime").glob("*/pcsx2-qt.exe"));assert digest(exe)==rec["application"]
    log=t/"emulog.txt";cmd=[str(exe),"-batch","-nogui","-nofullscreen","-datapath",str(data),"-logfile",str(log),"-fastboot","-unlimited",str(image)]
    kbd=Keyboard()
    si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
    begin=time.monotonic();wall=time.time();p=subprocess.Popen(cmd,cwd=exe.parent,startupinfo=si,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    position=0;fragment=b"";samples=[];events=[];last=-1;origin=None;phase="wait";phase_at=0;bad=0;stalls=[];complete=False
    def transition(name,k):
        nonlocal phase,phase_at
        if name!=phase:phase=name;phase_at=k
    try:
        while p.poll() is None and time.monotonic()-begin<780 and not complete:
            if not kbd.windows or not kbd.api.IsWindow(kbd.windows[0][0]):
                kbd.windows=[w for w in kbd.find(p.pid) if "tyrax.elf" in w[2].casefold()]
            if not log.exists():time.sleep(.02);continue
            with log.open("rb") as f:f.seek(position);b=f.read();position=f.tell()
            parts=(fragment+b).split(b"\n");fragment=parts.pop()
            for line in parts:
                if b"H15 pad k=" not in line:continue
                values=dict(re.findall(r"(\w+)=([-\d.,]+)",line.decode(errors="replace")))
                ints="k ok bits fly fast panel reason pages busy".split()
                item={k:int(values[k]) for k in ints}
                for key in ("h","yaw","asked","moved"):item[key]=float(values[key])
                item["axes"]=list(map(int,values["axes"].split(",")));item["pos"]=list(map(float,values["pos"].split(",")))
                k=item["k"];last=k
                sample=dict(**item,intended=sorted(kbd.pressed),phase=phase,hostSeconds=time.monotonic()-begin,
                            window=focus(kbd,kbd.windows[0][0]) if kbd.windows else None)
                samples.append(sample)
                if item["panel"] or not item["ok"] or not kbd.windows:continue
                if origin is None:origin=k
                elapsed=k-origin
                # Commands follow acknowledgements and bounded holds. The only repeated
                # key-down follows a recorded key-up at an intentional schedule boundary.
                if elapsed<80:new,keys="idle",set()
                elif elapsed<140:new,keys="walk-toggle",{"I"}
                elif elapsed<340:new,keys="walk",{"W"}
                elif elapsed<420:new,keys="released",set()
                elif elapsed<560:new,keys="walk-repress",{"W"}
                elif elapsed<690:new,keys="reverse",{"S"}
                elif elapsed<750:new,keys="fly-toggle",{"I","J"}
                elif elapsed<925:new,keys="climb",{"E","W"}
                elif phase not in ("east","turn","park","return","end"):
                    new,keys="north",{"A"}
                    if item["pos"][1]<=7650:new,keys="east",{"W"}
                elif phase=="east":new,keys=("turn",{"1","H"}) if item["pos"][0]>=32550 else ("east",{"W"})
                elif phase=="turn":new,keys=("park",{"1"}) if k-phase_at>=100 else ("turn",{"1","H"})
                elif phase=="park":new,keys=("return",{"1","S"}) if k-phase_at>=320 else ("park",{"1"})
                else:
                    new,keys="return",{"1","S"}
                    if item["pos"][0]<32480 and k-phase_at>=100:new,keys="end",set();complete=True
                stable=phase in ("north","east") and k-phase_at>=100 and item["asked"]==0 and item["moved"]==0
                bad=bad+1 if stable else 0
                if bad==8:
                    stalls.append(dict(k=k,phase=phase,record=len(samples)-1))
                    # Finish this ordinary hold as observed. The prescribed release/repress
                    # is an explicit diagnostic control, and stays distinct from a passing hold.
                    if len(stalls)<=2:
                        events.append(dict(k=k,action="explicit release following lost hold",previous=sorted(kbd.pressed)))
                        kbd.apply(p.pid,k,False,None,set());time.sleep(.12)
                    else:complete=False;break
                before=len(kbd.edges)
                transition(new,k);kbd.apply(p.pid,k,False,None,keys)
                if len(kbd.edges)>before:events.append(dict(k=k,phase=phase,edges=kbd.edges[before:],window=focus(kbd,kbd.windows[0][0]),hostSeconds=time.monotonic()-begin))
            if len(stalls)>2:break
            time.sleep(.025)
    finally:
        if p.poll() is None:
            if kbd.windows:kbd.apply(p.pid,last,False,None,set())
            p.terminate();p.wait(timeout=15)
        result=dict(complete=complete,disc=rec["disc"],elf=rec["elf"],profile=rec["profile"],application=rec["application"],
                 command=cmd,hostfs=False,override=False,start=wall,finish=time.time(),samples=samples,events=events,
                 allEdges=kbd.edges,windows=kbd.windows,stalls=stalls,log=digest(log),logPath=str(log))
        save(RESULTS/"controller15.json",result)
        print("Standalone flight",complete,"PAD samples",len(samples),"stalls",stalls,"last",last,flush=True)
if __name__=="__main__":run()
