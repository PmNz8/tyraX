"""Exercise the retail controller path with an ordinary disc and an isolated PCSX2 profile."""
import argparse, json, re, sys, time
from pathlib import Path

# Times in post-entry controller frames. Based on the short training flight.
LEGS=[(360,'3'),(380,'3DW'),(500,'3W'),(620,'W'),(640,'I'),(840,''),
      (920,'W'),(940,'IJS'),(1060,'JS'),(1140,'H'),(1320,'1'),(1380,'')]

def verify(area,rush,talon,ini,image,tag,boot=False):
    sys.path.insert(0,str(talon/'src'))
    from fly19 import runtime,process,close
    from dvd19 import Keys
    exe,data=runtime(area,rush,ini,disc=True)
    folder=area/'runs'/'disc'/tag
    folder.mkdir(parents=True,exist_ok=False)
    logfile=folder/'emulog.txt'
    p=process(exe,data,folder,['-fastboot',image])
    pad=Keys(p)
    start=time.monotonic()
    pos=0;remain=b'';origin=-1;command='';heldUntil=0.;snapUntil=0.
    hits=[];shots=[];pulse=[];events=[];flight=[]
    done=False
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
                m=re.search(r'(H15 pad |H19 |H20 |H17 pulse |H9 reveal |H6 mounted DVD ).*',s)
                if not m:continue
                line=m[0].strip();events.append(line)
                rec=dict(re.findall(r'(\w+)=([-\d.,]+)',line))
                if line.startswith('H17 pulse'):
                    pulse.append({k:int(v)for k,v in rec.items()})
                if line.startswith('H20 k='):
                    flight.append({k:int(v) for k,v in rec.items()})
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
                k=int(rec['k'])
                if origin<0:origin=k
                for until,keys in LEGS:
                    if k-origin<until:
                        if command!=keys:print('input',k,keys or 'neutral',flush=True)
                        command=keys
                        break
                else:done=True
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
    summary.update(modes=sorted({p['mode'] for p in flight}),
                   vmax=max(p['v'] for p in flight)/100,
                   bank=max(abs(p['roll']) for p in flight)/10,
                   orbit=max(abs(p['orbit']) for p in flight)/10,
                   final=flight[-1])
    print(summary)
    (folder/'disc.json').write_text(json.dumps(summary,indent=2))
    if not boot:
        assert any(p['animal'] in ('2','3') for p in hits) and any(p['animal'] in ('0','1') for p in hits)
        assert {0,1,2,3,4,6,7,8}<=set(summary['modes'])
        assert any(p['mode']==0 and p['v']>200 for p in flight)
        assert summary['bank']>=15 and summary['orbit']>90 and 30<summary['vmax']<=40
        assert abs(flight[-1]['orbit'])<10 and flight[-1]['v']==0
        assert not summary['invalid']

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('area','rush','talon','ini','image'):p.add_argument(arg,type=Path)
    p.add_argument('tag')
    p.add_argument('--boot',action='store_true')
    a=p.parse_args()
    verify(a.area.resolve(),a.rush.resolve(),a.talon.resolve(),a.ini.resolve(),a.image.resolve(),a.tag,a.boot)
