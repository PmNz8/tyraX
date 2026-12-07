"""Drive the ordinary PCSX2 pad in the owned window and measure the playable flight."""
import ctypes
from ctypes import wintypes
import json
import math
import os
from pathlib import Path
import struct
import sys
import time

sys.path.insert(0, os.environ["TYRAX_WINDOW_PAD_DIR"])
import window_pad
from disc_pine import elf_symbol

def sequence(proc,pine,symbols,output,cfg):
    dest=output/"controls"
    dest.mkdir(exist_ok=True)
    addr=elf_symbol(symbols,"terrainFlightSample")
    mb=elf_symbol(symbols,"qdvd_mailbox")
    def sample():
        frame,seconds,x,y,z,boost=struct.unpack("<I4fI",pine.read(addr,24))
        return dict(frame=frame,seconds=seconds,pos=[x,y,z],boost=boost)
    def advance(initial, duration):
        end=time.monotonic()+max(30,duration*12)
        while time.monotonic()<end:
            row=sample()
            if row["seconds"]>=initial["seconds"]+duration:return row
            if proc.poll() is not None:break
            time.sleep(.025)
        raise TimeoutError("game-time clock did not advance")
    deadline=time.monotonic()+110
    while not sample()["frame"]:
        if time.monotonic()>deadline:raise TimeoutError("ordinary player did not start")
        time.sleep(.06)
    user,windows=window_pad.windows(proc.pid)
    user.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    windows.sort(key=lambda w:w[2]!="Qt6111QWindowIcon")
    def key(hwnd,k,down):
        vk=ord(k)
        lp=(user.MapVirtualKeyW(vk,0)<<16)|1
        if not down:lp|=0xc0000000
        if not user.PostMessageW(hwnd,0x100 if down else 0x101,vk,lp):raise ctypes.WinError()
    controls=cfg["Pad1"]
    bindings={"LRight":"D","LUp":"W","R2":"3","Cross":"K","Square":"J","RRight":"H"}
    for action,k in bindings.items():
        if "Keyboard/"+k not in controls.get(action,""):raise ValueError((action,controls.get(action)))
    actions=[]
    def measure(hwnd,label,keys,duration,target=None):
        for k in keys:key(hwnd,k,True)
        try:
            a=advance(sample(),.22)
            b=advance(a,duration)
        finally:
            for k in reversed(keys):key(hwnd,k,False)
        advance(sample(),.15)
        seconds=b["seconds"]-a["seconds"]
        distance=math.dist(a["pos"],b["pos"])
        rate=distance/seconds
        row=dict(label=label,keys=keys,start=a,end=b,metres=distance,
                 simulationSeconds=seconds,metresPerSecond=rate,target=target)
        if target is not None:row["withinTolerance"]=abs(rate-target)<=max(.025,.013*target)
        return row
    hwnd=None
    for hw,_,_ in windows:
        if measure(hw,"detect",["D"],.3,20)["withinTolerance"]:
            hwnd=hw;break
    if hwnd is None:raise RuntimeError("no owned pad window moved the player at the intended speed")
    for label,keys,seconds,rate in (
            ("idle",[],.4,0),("ascend",["K"],1.5,20),("normal",["D"],3,20),
            ("boost",["D","3"],3,40),("diagonal",["D","W"],1.2,20),
            ("heading-before",["W"],.7,20),("turn",["H"],.5,0),
            ("heading-after",["W"],.7,20),("descend",["J"],.4,20),("release",[],.4,0)):
        actions.append(measure(hwnd,label,keys,seconds,rate))
        (dest/"flight.json").write_text(json.dumps(actions,indent=2))
    def vector(r):return [y-x for x,y in zip(r["start"]["pos"],r["end"]["pos"])]
    u,v=map(vector,(actions[5],actions[7]))
    def angle_between(u,v):
        cos=sum(x*y for x,y in zip(u,v))/(math.hypot(*u)*math.hypot(*v))
        return math.degrees(math.acos(max(-1,min(1,cos))))
    angle=angle_between(u,v)
    initial_angle=angle
    if angle<=2:
        # A newly opening emulator window may release a held virtual key. Preserve
        # the failed turn and run a second, independently bracketed direction test.
        before=measure(hwnd,"heading-retry-before",["W"],.7,20)
        rotation=measure(hwnd,"turn-retry",["H"],1.05,0)
        after=measure(hwnd,"heading-retry-after",["W"],.7,20)
        actions.extend((before,rotation,after))
        angle=angle_between(vector(before),vector(after))
    passed=all(row["withinTolerance"] for row in actions) and angle>2 and vector(actions[1])[1]>0 and vector(actions[8])[1]<0
    words=struct.unpack("<22I",pine.read(mb,88))
    result=dict(passed=passed,headingChangeDeg=angle,firstHeadingChangeDeg=initial_angle,readCount=words[6],CRC=words[8],submits=words[9],actions=actions)
    (dest/"flight.json").write_text(json.dumps(result,indent=2)+"\n")
    if not passed:raise AssertionError(result)
    return dict(passed=True,turnDegrees=angle,reads=words[6])

