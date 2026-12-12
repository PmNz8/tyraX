"""Optical PLAY, nominal host pacing, one fixed valley route without F8.

Run after both ordinary boot checks in an independent recovery. The clock
samples are 20-update windows. They are never substituted for game timing.
"""
import argparse
import inspect
from pathlib import Path
import re
import shutil
import numpy as np
from run17 import WORK, BASE, RESULTS, read_json, save, sha, disc
from walkthrough17 import COMMANDS, pad
from padcheck17 import analyse, summary

# Reverse the launch order on the second pair. No alternate guest program.
ORDER=('minC-1','play17-1','play17-2','minC-2')
EXTRA=('play17-3','minC-3')
OUT=RESULTS/'cadence17'


def source():
    code=inspect.getsource(pad.input15.run)
    assert code.count('minB')==3
    before,tail=code.split('                if elapsed<80:new,keys=',1)
    after=tail[tail.index('                stable=phase'):]
    after=after.replace('("north","east")','("south","turnback")')
    before=before.replace('    launch("minB","disc")','')
    before=before.replace('t=WORK/"pad-standalone"','t=SCRATCH')
    assert before.count('if t.exists():t=WORK/("pad-standalone-"+str(time.time_ns()))')==1
    before=before.replace('if t.exists():t=WORK/("pad-standalone-"+str(time.time_ns()))',
                          'assert not t.exists()')
    assert before.count('"-unlimited",')==1
    before=before.replace('"-unlimited",','')
    after=after.replace('RESULTS/"controller15.json"','EVIDENCE')
    code=before+COMMANDS+after
    assert code.count('minB')==2 and code.count('SCRATCH')==code.count('EVIDENCE')==1
    assert 'launch(' not in code and 'unlimited' not in code
    return code


def check(folder,arm):
    result=folder/'results'
    job=read_json(result/arm/'disc/run.json')
    ref=read_json(RESULTS/'play17/disc/run.json')
    assert not job['hostfs'] and not job['pine'] and '-elf' not in job['flags']
    for k in ('application','profile','bios','speed','gs'):
        assert job[k]==ref[k]
    proof=read_json(RESULTS/'regenerated17.json')
    official=proof['base'] if arm=='minC' else proof['programs']
    image=official['disc'] if arm=='minC' else proof['discs']['candidate']
    build=official[arm] if arm=='minC' else official[arm]['elf']
    assert job['disc']==image['sha256']
    assert job['elf']==build['sha256']
    return job


def acquire(order=None,verify=check):
    for name in (ORDER if order is None else order):
        arm=name.split('-')[0]
        folder=BASE if arm=='minC' else WORK
        job=verify(folder,arm)
        target=OUT/name
        log=target/'emulog.txt'
        path=target/'controller.json'
        scratch=WORK/'pad-cadence'/name
        if not path.exists():
            if (WORK/'hold17').exists():
                raise SystemExit('Paused before '+name)
            assert not scratch.exists()
            image=disc('base' if arm=='minC' else 'candidate')
            assert image.resolve()==(folder/'candidate.iso').resolve()
            target.mkdir(parents=True,exist_ok=True)
            runtime=dict(vars(pad.input15),WORK=folder,RESULTS=folder/'results',
                         SCRATCH=scratch,EVIDENCE=path)
            exec(compile(source().replace('minB',arm),'<paced PLAY>','exec'),runtime)
            print('Ordinary paced valley',name,flush=True)
            runtime['run']()
        rec=read_json(path)
        assert rec['disc']==job['disc'] and rec['elf']==job['elf']
        assert Path(rec['logPath']).resolve()==(scratch/'emulog.txt').resolve()
        for f,dst in [('emulog.txt',log),('data/PCSX2/inis/PCSX2.ini',target/'profile.txt')]:
            if not dst.exists():
                shutil.copyfile(scratch/f,dst)
            assert sha(scratch/f)==sha(dst)
        assert not list((scratch/'data/PCSX2/Snapshots').rglob('*.png'))
        assert rec['complete'],name


def window(path,log,profile,job,shots=False):
    proof=analyse(path,log)
    data=read_json(path)
    for k in ('disc','elf','profile','application'):
        assert proof[k]==job[k]
    assert proof['hostLimited'] and not data['hostfs'] and not data['override']
    ini=profile.read_text(encoding='utf-8-sig').splitlines()
    for setting in ('EnablePINE = false','HostFs = false','EECycleRate = 0','EECycleSkip = 0',
                    'fastCDVD = false','NominalScalar = 1','FramerateNTSC = 59.94'):
        assert setting in ini,setting
    raw=log.read_text(errors='replace')
    stamp={int(k):float(s.replace(',','.')) for s,k in
           re.findall(r'^\[\s*([0-9.,]+)\].*?H15 pad k=(\d+) ',raw,re.M)}
    valid=[r for r in data['samples'] if r['ok'] and not r['panel']]
    assert valid and all(r['k'] in stamp for r in valid)
    assert any(r['moved'] and not r['fly'] for r in valid)
    assert any(r['moved'] and r['fast'] and r['fly'] for r in valid)
    assert max(r['pos'][1] for r in valid)>=14400
    assert abs(valid[-1]['pos'][1]-13324.25)<40
    good=[(a,b) for a,b in zip(valid,valid[1:]) if b['k']==a['k']+20]
    phases=[]
    for a,b in good:
        delay=stamp[b['k']]-stamp[a['k']]
        # A read may begin and finish entirely between samples. These flags
        # describe only the endpoints and do not locate the stall in a frame.
        def page(r):
            return r['busy'] if r['busy']!=4294967295 else None
        phases.append(dict(k=a['k'],seconds=delay,phase=a['phase'],endPhase=b['phase'],
            before=page(a),after=page(b),startZ=a['pos'][1],endZ=b['pos'][1],
            slots=[a['pages'],b['pages']],requested=[a['asked'],b['asked']]))
    busy=[p for p in phases if p['before'] is not None or p['after'] is not None]
    seconds=np.array([v['seconds'] for v in phases])
    assert len(seconds) and np.all(seconds>=0)
    elapsed=stamp[valid[-1]['k']]-stamp[valid[0]['k']]
    return dict(pad=proof,usesF8=shots,starts=valid[0]['k'],ends=valid[-1]['k'],
        hostSeconds=elapsed,guestStepsPerHostSecond=(valid[-1]['k']-valid[0]['k'])/elapsed,
        clock='PCSX2 log timestamps',pauses=raw.count('(VMManager) Pausing...'),
        windows=len(good),skipped=len(valid)-1-len(good),
        medianMs=float(np.median(seconds)*1000),p95Ms=float(np.percentile(seconds,95)*1000),
        p99Ms=float(np.percentile(seconds,99)*1000),peakMs=float(max(seconds)*1000),
        sampledReadWindows=busy,over350ms=[v for v in phases if v['seconds']>.350])


def measure():
    report={}
    for name in ORDER:
        arm=name.split('-')[0]
        job=check(BASE if arm=='minC' else WORK,arm)
        p=OUT/name
        report[name]=window(p/'controller.json',p/'emulog.txt',p/'profile.txt',job)
    p=RESULTS/'tour17'
    report['play17-F8']=window(RESULTS/'valley-pad.json',p/'emulog.txt',p/'profile.txt',
                              check(WORK,'play17'),True)
    for k,v in report.items():
        print(k,v['windows'],v['guestStepsPerHostSecond'],v['peakMs'],
              [w['k'] for w in v['over350ms']],v['pad']['stalls'],flush=True)
    save(RESULTS/'tables/cadence17.json',report)


def compare(prior):
    assert prior!=WORK
    assert read_json(prior/'results/regenerated17.json')==read_json(RESULTS/'regenerated17.json')
    report=read_json(RESULTS/'tables/cadence17.json')
    primary=prior.parent/'base/game'
    if not primary.is_dir():
        # The original pre-development gate called its separate directory baza.
        primary=prior.parent/'baza/game'
    controls=dict(primaryA=summary(primary), primaryB=summary(prior),
                  confirmationA=summary(BASE), confirmationB=summary(WORK))
    assert controls['confirmationB']['valley']==report['play17-F8']['pad']
    for group in controls.values():
        for r in group.values():
            assert all(r[k]==report['minC-1']['pad'][k] for k in ('application','profile'))
    print('Long route input episodes',
          {k:len(v['long']['stalls']) for k,v in controls.items()})
    save(RESULTS/'tables/pad17.json',dict(ordinary=controls,paced=report))


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('tasks',nargs='+',choices=['acquire','measure','compare'])
    args.add_argument('--primary',type=Path)
    args.add_argument('--extra-pair',action='store_true',
                       help='append both controls after the original four, retaining every sample')
    opts=args.parse_args()
    if opts.extra_pair:
        ORDER=ORDER+EXTRA
    for stage in opts.tasks:
        if stage=='acquire':acquire()
        elif stage=='measure':measure()
        else:compare(opts.primary.resolve())
