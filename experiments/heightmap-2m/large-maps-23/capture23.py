"""Record the decoded SPU2 signal and frames in one private PCSX2 2.8.2 session."""
import argparse
from pathlib import Path
import re
import sys
import time

# Same climb, dive, footsteps and catches as the Cirrus DVD check.
LEGS = [(360,'3'),(380,'3DW'),(500,'3W'),(620,'W'),(640,'I'),(840,''),
        (920,'W'),(940,'IJS'),(1940,'JSE'),(2060,'JH'),(2140,'J'),
        (2690,'W'),(2790,'1'),(2810,'I'),(3030,'')]


def messages(path):
    # Include any accumulated diagnostics flushed with the final pad state.
    text=path.read_text(encoding="utf-8",errors="replace")
    return re.findall(r"(?:H15 pad |H19 |H20 |H17 pulse |H9 reveal |H6 mounted DVD |H23 ).*",text)


def record(a):
    sys.path.insert(0,str(a.project/'Etap19/Wydanie/src'))
    import fly19
    from dvd19 import Keys
    exe,data = fly19.runtime(a.area,a.project/'Etap18/Wydanie',a.ini,disc=True)
    folder = a.area/'runs'/'disc'/a.tag
    folder.mkdir(parents=True,exist_ok=False)
    conf = data/'PCSX2/inis/PCSX2.ini'
    ini = fly19.cfg()
    ini.read(conf,encoding="utf-8-sig")
    ini['Folders']['Videos']=str(folder)
    ini['Hotkeys'].update(ToggleVideoCapture='Keyboard/V',TogglePause='',OpenPauseMenu='')
    ini['EmuCore/GS'].update(EnableAudioCapture='true',EnableVideoCapture='true',
        CaptureContainer='mkv',VideoCaptureCodec='libx264',AudioCaptureCodec='flac',
        VideoCaptureAutoResolution='false',VideoCaptureWidth='448',VideoCaptureHeight='448',
        VideoCaptureBitrate='9000',OsdShowVideoCapture='false',OsdShowIndicators='false')
    ini['SPU2/Output'].update(Backend='Null',StandardVolume='100',OutputMuted='false')
    with conf.open('w',encoding='utf-8') as f:
        ini.write(f)
    logfile = folder/'emulog.txt'
    p = fly19.process(exe,data,folder,['-fastboot',a.image])
    pad = Keys(p)
    pos,remain,origin,command,hold = 0,b'',-1,'',0.
    started = time.monotonic()
    events = []
    end = 0
    recording = False
    try:
        while p.poll() is None and time.monotonic()-started < a.frames/50+22:
            time.sleep(.012)
            if not logfile.exists():
                continue
            with logfile.open('rb') as f:
                f.seek(pos)
                b = f.read()
                pos = f.tell()
            parts = (remain+b).split(b'\n')
            remain = parts.pop()
            for item in parts:
                s=item.decode(errors='replace')
                if 'H6 FAIL' in s or 'H17 lost-post' in s or 'H23 ready=0' in s:
                    raise RuntimeError(s)
                m=re.search(r'(H15 pad |H19 |H20 |H17 pulse |H9 reveal |H6 mounted DVD |H23 ).*',s)
                if not m:
                    continue
                line=m[0].strip()
                events.append(line)
                rec=dict(re.findall(r'(\w+)=([-\d.,]+)',line))
                if line.startswith("H23 ") and ("k" not in rec or int(rec["k"])%500==0):
                    print(line,flush=True)
                if line.startswith('H19 k='):
                    if int(rec['hit']):
                        print('Hunt',line,flush=True)
                    if pad.target and int(rec['ready']) and time.monotonic()>=hold:
                        hold=time.monotonic()+.16
                if end or not line.startswith('H15 pad ') or rec['ok']!='1':
                    continue
                if not pad.target and not pad.find():
                    continue
                k=int(rec['k'])
                if not recording:
                    pad.push('V')
                    time.sleep(.045)
                    pad.push('')
                    recording=True
                if rec['panel']!='0':
                    continue
                if origin<0:
                    origin=k
                if k-origin>=a.frames:
                    pad.push('V')
                    time.sleep(.055)
                    pad.push('')
                    end=time.monotonic()
                    recording=False
                    continue
                command=next((keys for until,keys in LEGS if k-origin<until),'')
            if end:
                if time.monotonic()-end>.95:
                    break
            elif pad.target:
                pad.push(command+('K' if time.monotonic()<hold else ''))
        if not end:
            raise RuntimeError("Flight did not reach the last input")
    finally:
        if pad.target and pad.owned(pad.target):
            if recording:
                pad.push('V')
                time.sleep(.05)
            pad.push('')
        fly19.close(p)
        if logfile.exists():
            events=messages(logfile)
        (folder/'game.log').write_text('\n'.join(events)+'\n')
    print([x.name for x in folder.glob("*.mkv")],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('project','area','ini','image'):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument('tag')
    p.add_argument('--frames',type=int,default=3200)
    record(p.parse_args())
