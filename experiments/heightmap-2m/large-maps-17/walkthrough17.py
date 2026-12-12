"""Replay a short ordinary-stick trip from the PLAY spawn into mountain shadow."""
from pathlib import Path
import inspect
from shots17 import drain, with_drain, audit
import shutil
import sys
import numpy as np
from run17 import WORK, RESULTS, disc, read_json, save, sha, BAKE
from bake17 import MASTER
import disc_input16 as pad

# Use the same decoded controller samples, focus checks and isolated process as
# the long DVD test. Only inputs, names, capture interval and endpoint differ.
COMMANDS = '''
                z = item["pos"][1]
                if elapsed < 80:
                    new,keys = "idle",set()
                elif elapsed < 140:
                    new,keys = "speed",{"J"}
                elif elapsed < 340:
                    new,keys = "climb",{"E"}
                elif phase not in ("land","walk","launch","turnback","home"):
                    new,keys = ("land",{"I"}) if z >= 14400 else ("south",{"D"})
                elif phase == "land" and (k-phase_at < 280 or item["h"] > 2.01):
                    new,keys = "land",set()
                elif phase == "land" or phase == "walk" and k-phase_at < 150:
                    new,keys = "walk",{"A"}
                elif phase == "walk":
                    new,keys = "launch",{"I"}
                elif phase == "launch" and k-phase_at < 190:
                    new,keys = "launch",{"E"}
                elif z > 13340 and phase != "home":
                    new,keys = "turnback",{"A"}
                else:
                    new,keys = "home",set()
                    if phase == "home" and k-phase_at >= 140:
                        complete = True
                if elapsed > 6200:
                    raise RuntimeError("Return trip exceeded the expected length")
'''

def drive(realtime=False):
    boot = read_json(RESULTS/'play17/disc/run.json')
    assert not boot['hostfs'] and '-elf' not in boot['flags']
    assert sha(disc('candidate')) == boot['disc']
    assert not (WORK/'pad-valley').exists()
    driver = inspect.getsource(pad.input15.run)
    assert driver.count('minB') == 3 and driver.count('pad-standalone') == 2
    before, tail = driver.split('                if elapsed<80:new,keys=', 1)
    after = tail[tail.index('                stable=phase'):]
    after = after.replace('("north","east")','("south","turnback")')
    # A prior boot is mandatory. Do not refresh it or touch other profiles.
    before = before.replace('    launch("minB","disc")','')
    driver = (before+COMMANDS+after).replace('minB','play17').replace('pad-standalone','pad-valley')
    driver = driver.replace('controller15.json','valley-pad.json')
    if realtime:
        assert driver.count('"-unlimited",') == 1
        driver = driver.replace('"-unlimited",','')
    assert 'launch(' not in driver and 'pad-standalone' not in driver
    capture = inspect.getsource(pad.NativeShots)
    gap = next(line for line in capture.splitlines() if 'gap = ' in line)
    capture = capture.replace(gap, '        gap = 120')
    env = dict(vars(pad))
    exec(compile(capture,'<optical valley shots>','exec'),env)
    driver = with_drain(driver)
    runtime = dict(vars(pad.input15), Keyboard=env['NativeShots'],drain=drain)
    exec(compile(driver,'<optical valley drive>','exec'),runtime)
    runtime['run']()
    out = RESULTS/'tour17'
    out.mkdir(exist_ok=True)
    records = read_json(RESULTS/'valley-pad.json')
    game = Path(records['logPath']).parent
    assert game.resolve() == (WORK/'pad-valley').resolve()
    shutil.copyfile(game/'emulog.txt',out/'emulog.txt')
    shutil.copyfile(game/'data/PCSX2/inis/PCSX2.ini',out/'profile.txt')
    files = sorted((game/'data/PCSX2/Snapshots').rglob('*.png'),key=lambda p:p.stat().st_mtime_ns)
    shots = []
    for i, p in enumerate(files):
        target = out/f'play-{i:02d}.png'
        shutil.copyfile(p,target)
        shots.append(dict(name=target.name,sha256=sha(p),saved=p.stat().st_mtime))
    save(out/'frames.json',dict(saved=shots,requested=env['NativeShots'].shots))


def inspect_route(realtime=False):
    root = RESULTS/'tour17'
    info = read_json(RESULTS/'valley-pad.json')
    assert info['complete'] and not info['stalls'] and not info['hostfs'] and not info['override']
    assert ('-unlimited' not in info['command']) == realtime, 'Use a fresh directory to change host pacing'
    frames = read_json(root/'frames.json')
    # F8 is asynchronous. Keep requests separate from actual native screenshots.
    assert len(frames['saved']) >= 12
    h = np.memmap(MASTER,'<f4','r',shape=(16385,16385))
    f = np.memmap(BAKE/'field.bin','u1','r',shape=(16385,16385,4))
    source = np.memmap(BAKE/'blocker.u16','<u2','r',shape=(16385,16385))
    samples = []
    for row in info['samples']:
        if not row['ok'] or row['panel']:
            continue
        x,z = (round(v/2) for v in row['pos'])
        offset = int(source[z,x])
        dy = float(h[z+offset,x]) - float(h[z,x])
        samples.append(dict(k=row['k'],phase=row['phase'],pos=row['pos'],h=row['h'],
            moved=row['moved'],fly=row['fly'],fast=row['fast'],yaw=row['yaw'],cell=[2*x,2*z],
            y=float(h[z,x]),sun=int(f[z,x,0]),sky=int(f[z,x,2]),blockerDistance=2*offset,
            rise=dy,clearance=2*offset*np.tan(np.deg2rad(20.))-dy))
    walk = [s for s in samples if s['phase']=='walk' and s['moved'] and not s['fly']]
    assert walk and all(s['sun']==0 and s['clearance']<0 for s in walk)
    assert all(abs(s['pos'][0]-19449.5)<.2 and abs(s['yaw'])<.01 for s in samples)
    crossings = {}
    for key in ('south','turnback'):
        moves = [s for s in samples if s['phase']==key and s['moved'] and s['fly'] and s['fast']]
        assert moves
        order = [255, -1, 0] if key=='south' else [0,-1,255]
        events = []
        last = None
        for s in moves:
            code = s['sun'] if s['sun'] in (0,255) else -1
            if last!=code:
                events.append(dict(step=s['k'],metres=round(abs(s['pos'][1]-13324.25),3),zone=code))
                last=code
        assert [s['zone'] for s in events] == order
        crossings[key] = events
    trace = dict(disc=info['disc'],elf=info['elf'],hostfs=info['hostfs'],override=info['override'],
        samples=len(samples),images=len(frames['saved']),requests=len(frames['requested']),
        validWalk=len(walk),crossings=crossings,landed=walk[0],last=samples[-1])
    if realtime:
        profile = (root/'profile.txt').read_text(encoding='utf-8-sig').splitlines()
        assert 'NominalScalar = 1' in profile and 'FramerateNTSC = 59.94' in profile
        log = (root/'emulog.txt').read_text(errors='replace')
        valid = [s for s in info['samples'] if s['ok'] and not s['panel']]
        start, end = valid[0], valid[-1]
        seconds = end['hostSeconds'] - start['hostSeconds']
        trace['pacing'] = dict(hostLimited=True, steps=[start['k'],end['k']],
            hostSeconds=seconds, guestStepsPerHostSecond=(end['k']-start['k'])/seconds,
            pauses=log.count('(VMManager) Pausing...'))
    save(root/'samples.json',samples)
    save(root/'summary.json',trace)
    print(trace,flush=True)


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--realtime']):
        raise SystemExit('usage: walkthrough17.py [--realtime]')
    realtime = '--realtime' in sys.argv
    if not (RESULTS/'tour17/frames.json').exists():
        drive(realtime)
    inspect_route(realtime)
    current=audit(RESULTS)
    print('Validated native images',current,flush=True)
    assert all(not q['truncated'] for q in current.values()),current
