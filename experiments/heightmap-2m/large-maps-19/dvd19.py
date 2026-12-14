"""Short DVD-only smoke flight. Send ordinary key edges only to our own game window."""
from pathlib import Path
import argparse,ctypes,json,re,time
from ctypes import wintypes as wt
from fly19 import runtime,process,close

class Keys:
    def __init__(self,p):
        self.p=p
        self.api=ctypes.WinDLL('user32',use_last_error=True)
        self.callback=ctypes.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
        self.api.GetWindowThreadProcessId.argtypes=(wt.HWND,ctypes.POINTER(wt.DWORD))
        self.api.GetWindowTextW.argtypes=(wt.HWND,wt.LPWSTR,ctypes.c_int)
        self.api.GetClassNameW.argtypes=(wt.HWND,wt.LPWSTR,ctypes.c_int)
        self.api.PostMessageW.argtypes=(wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM)
        self.held=set()
        self.target=None
    def owned(self,h):
        pid=wt.DWORD()
        self.api.GetWindowThreadProcessId(h,ctypes.byref(pid))
        return pid.value==self.p.pid and self.p.poll() is None
    def find(self):
        @self.callback
        def visit(h,_):
            if self.owned(h):
                title=ctypes.create_unicode_buffer(256)
                cl=ctypes.create_unicode_buffer(128)
                self.api.GetWindowTextW(h,title,256)
                self.api.GetClassNameW(h,cl,128)
                if 'QWindow' in cl.value and 'tyrax.elf' in title.value.lower():
                    self.target=h
            return True
        self.api.EnumWindows(visit,0)
        return bool(self.target)
    def push(self,keys):
        keys=set(keys)
        for k in sorted(self.held^keys):
            h=self.target
            if not h or not self.owned(h):raise RuntimeError('No game window')
            down=k in keys
            vk=0x77 if k=='*' else ord(k)
            flags=1|(self.api.MapVirtualKeyW(vk,0)<<16)|(0 if down else (3<<30))
            if not self.api.PostMessageW(h,0x100 if down else 0x101,vk,flags):
                raise ctypes.WinError()
        self.held=keys

def verify(area,rush,ini,image,tag,boot=False):
    exe,data=runtime(area,rush,ini,disc=True)
    folder=area/'runs'/'disc'/tag
    folder.mkdir(parents=True,exist_ok=False)
    logfile=folder/'emulog.txt'
    p=process(exe,data,folder,['-fastboot',image])
    pad=Keys(p)
    start=time.monotonic()
    pos=0;remain=b'';origin=-1;command='';heldUntil=0.;snapUntil=0.
    stage='wait';switch=0;hits=[];shots=[];pulse=[];events=[]
    done=False
    def change(to,k):
        nonlocal stage,switch
        stage=to;switch=k
        print(k,stage,flush=True)
    try:
        while p.poll() is None and time.monotonic()-start<70 and not done:
            time.sleep(.012)
            if not logfile.exists():continue
            with logfile.open('rb') as f:
                f.seek(pos);b=f.read();pos=f.tell()
            parts=(remain+b).split(b'\n');remain=parts.pop()
            for item in parts:
                s=item.decode(errors='replace')
                if 'H6 FAIL' in s or 'H17 lost-post' in s:raise RuntimeError(s)
                m=re.search(r'(H15 pad |H19 |H17 pulse |H9 reveal |H6 mounted DVD ).*',s)
                if not m:continue
                line=m[0].strip();events.append(line)
                rec=dict(re.findall(r'(\w+)=([-\d.,]+)',line))
                if line.startswith('H17 pulse'):
                    pulse.append({k:int(v)for k,v in rec.items()})
                if line.startswith('H19 k='):
                    if int(rec['hit']):
                        hits.append(rec)
                        print('Hunt',line,flush=True)
                    if boot and int(rec['k'])>=140:
                        done=True;break
                    if not boot and pad.target and int(rec['ready']) and time.monotonic()>=heldUntil:
                        heldUntil=time.monotonic()+.16
                        snapUntil=time.monotonic()+.09
                        shots.append(int(rec['k']))
                if boot or not line.startswith('H15 pad '):continue
                if rec['panel']!='0' or rec['ok']!='1':continue
                if not pad.target and not pad.find():continue
                k=int(rec['k']);x,z=map(float,rec['pos'].split(','))
                if origin<0:origin=k;change('road',k)
                if stage=='road':
                    command='W' if x<19575 else 'WQ'
                    if x>=19631:change('meadow',k)
                if stage=='meadow':
                    command=('D' if z<13352 else 'A' if z>13360 else '')+('W' if x<19632 else 'S' if x>19640 else '')
                    if not command or k-switch>=240:change('land',k)
                if stage=='land':
                    command='I' if k-switch<20 else ''
                    if k-switch>=80:change('walk',k)
                if stage=='walk':
                    command='W'
                    if k-switch>=60:change('takeoff',k)
                if stage=='takeoff':
                    command='IJ' if k-switch<20 else 'WE'
                    if k-switch>=100:change('orbit',k)
                if stage=='orbit':
                    command='1H'
                    if k-switch>=60:change('park',k)
                if stage=='park':
                    command=''
                    if k-switch>=100:done=True
                if k-origin>1500:raise RuntimeError('DVD control route exceeded expected duration')
            if not boot and pad.target:
                pad.push(command+('K' if time.monotonic()<heldUntil else '')+('*' if time.monotonic()<snapUntil else ''))
        if not done:raise RuntimeError('DVD did not complete the input sequence')
    finally:
        if pad.target and pad.owned(pad.target):pad.push('')
        close(p)
        (folder/'game.log').write_text('\n'.join(events)+'\n')
    assert any('H6 mounted DVD' in r for r in events)
    summary=dict(mode='disc',hostfs=False,override=False,boot=boot,hits=hits,snaps=shots,
                 **{k:sum(p[k] for p in pulse) for k in ('n','late','lost','invalid')},
                 **{k:max((p[k] for p in pulse),default=0) for k in ('heap','depth','service')})
    print(summary)
    (folder/'disc.json').write_text(json.dumps(summary,indent=2))
    if not boot:
        assert any(p['animal'] in ('2','3') for p in hits) and any(p['animal'] in ('0','1') for p in hits)
        assert any('fly=0 'in s and 'moved=0.0' in s for s in events)
        assert any('fly=1 fast=1' in s for s in events)
        assert not summary['invalid']

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('area','rush','ini','image'):p.add_argument(arg,type=Path)
    p.add_argument('tag')
    p.add_argument('--boot',action='store_true')
    a=p.parse_args()
    verify(a.area.resolve(),a.rush.resolve(),a.ini.resolve(),a.image.resolve(),a.tag,a.boot)
