"""Observe only the launched PCSX2. Optional keyboard messages target its own Qt window."""
from pathlib import Path
import ctypes
from ctypes import wintypes as wt
import gzip,json,re,statistics,time
import psutil
import guest6

class Keyboard:
    def __init__(self):
        api=ctypes.WinDLL("user32",use_last_error=True)
        self.api=api
        self.callback=ctypes.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
        api.GetWindowThreadProcessId.argtypes=(wt.HWND,ctypes.POINTER(wt.DWORD))
        api.GetClassNameW.argtypes=(wt.HWND,wt.LPWSTR,ctypes.c_int)
        api.GetWindowTextW.argtypes=(wt.HWND,wt.LPWSTR,ctypes.c_int)
        api.PostMessageW.argtypes=(wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM)
        self.pressed=set()
        self.windows=[]
        self.edges=[]
    def find(self,pid):
        found=[]
        @self.callback
        def visit(hwnd,_):
            owner=wt.DWORD()
            self.api.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
            if owner.value!=pid:return True
            title=ctypes.create_unicode_buffer(256);cls=ctypes.create_unicode_buffer(128)
            self.api.GetWindowTextW(hwnd,title,256);self.api.GetClassNameW(hwnd,cls,128)
            if "QWindow" in cls.value and title.value and "PCSX2" not in title.value:
                found.append((int(hwnd),cls.value,title.value))
            return True
        self.api.EnumWindows(visit,0)
        return found
    def apply(self,pid,k,screen,release,keys=None):
        if not self.windows:self.windows=self.find(pid)
        if not self.windows:return
        # The 24-step guest markers are sampled on the host. Judge the actual
        # response from the guest trace, including the observed delay.
        j=k-release if release is not None else -1
        if keys is not None:pass
        elif screen:keys=set("WIJ" if k<48 else "W")
        elif j<72:keys=set("WQ")
        elif j<120:keys=set()
        elif j<144:keys=set("WJ")
        elif j<264:keys=set("W1HQ")
        elif j<312:keys=set("WE")
        elif j<336:keys=set("I")
        elif j<430:keys=set()
        elif j<540:keys=set("W")
        elif j<564:keys=set("I")
        elif j<610:keys=set("E")
        elif j<780:keys=set("S")
        else:keys=set()
        for key in sorted(keys^self.pressed):
            down=key in keys;vk=ord(key);scan=self.api.MapVirtualKeyW(vk,0)
            flags=1|(scan<<16)|(0 if down else (3<<30))
            for hwnd,_,_ in self.windows:
                ok=self.api.PostMessageW(hwnd,0x100 if down else 0x101,vk,flags)
                self.edges.append([k,key,down,hwnd,bool(ok)])
        self.pressed=keys

def run(elf,work,image,config,single=False,keyboard=False,shortreturn=False):
    origin=guest6.D
    if single:
        profile=origin/"benchmark-profile.ini";data=profile.read_bytes()
        assert data.count(b"vuThread = true")==1
        guest6.D=work.parent.parent.parent/"profiles/single-vu"
        guest6.D.mkdir(parents=True,exist_ok=True)
        (guest6.D/"benchmark-profile.ini").write_bytes(data.replace(b"vuThread = true",b"vuThread = false"))
    monitor=Keyboard() if keyboard else None
    stamps=[];markers=[];cpu=[];wall=time.time();begin=time.perf_counter()
    last={};pos=0;remainder=b"";cost=[];process=None;release=None;startOfGuest=None;turn=None;returned=None
    def observe(proc,folder):
        nonlocal last,pos,remainder,process,release,startOfGuest,turn,returned
        a=time.perf_counter()
        if process is None:
            process=psutil.Process(proc.pid);startOfGuest=process.create_time()
            psutil.cpu_percent()
        if not stamps or a-begin-stamps[-1][0]>=.018:
            current={t.id:round((t.user_time+t.system_time)*1000,3) for t in process.threads()}
            diff={i:x for i,x in current.items() if last.get(i)!=x}
            stamps.append([a-begin,diff]);last=current
        if len(cpu)<int(a-begin):cpu.append(psutil.cpu_percent())
        log=work/"emulog.txt"
        if log.exists():
            with log.open("rb") as f:
                f.seek(pos);b=f.read();pos=f.tell()
            parts=(remainder+b).split(b"\n");remainder=parts.pop()
            for line in parts:
                s=line.decode(errors="replace").strip()
                if "H12 mark " in s or "H12 input " in s:markers.append([a-begin,s])
                if monitor and (match:=re.search(r"H12 input k=(\d+) panel=(\d+)",s)):
                    k,screen=map(int,match.groups())
                    if not screen and release is None:release=k
                    keys=None
                    if shortreturn:
                        x=float(re.search(r" x=([-\d.]+)",s)[1])
                        j=k-release if release is not None else -1
                        if turn is None and x>=19449.5+1450:turn=k
                        if turn is not None and x<=19449.5:returned=k
                        if screen or returned is not None:keys=set()
                        elif j<24:keys=set("1WJ")
                        elif turn is None:keys=set("1W")
                        elif k-turn<190:keys=set("1H")
                        else:keys=set("1S")
                    monitor.apply(proc.pid,k,screen,release,keys)
        cost.append((time.perf_counter()-a)*1000)
    try:
        guest6.run(elf,work,image,config,timeout=560,observe=observe)
    finally:
        guest6.D=origin
        evidence=dict(clock="host perf_counter seconds",wallStart=wall,processCreate=startOfGuest,samples=stamps,
                markers=markers,callbacks=len(cost),callbackMsSum=sum(cost),callbackMsMax=max(cost,default=0),
                windows=monitor.windows if monitor else [],keyboard=monitor.edges if monitor else [])
        (work/"threads.json.gz").write_bytes(gzip.compress(json.dumps(evidence,separators=(",",":")).encode(),mtime=0))
        (work/"host.json").write_text(json.dumps(dict(start=wall,finish=time.time(),systemCpuPct=cpu,
            logical=psutil.cpu_count(),memoryAvailable=psutil.virtual_memory().available)),encoding="utf-8")
