"""Compare southern incidents with repeats of two static exposures.

Run inside the separate focus directory. Additional directories are optional
prior screens with their own receipts, never a source of current timings.
"""
import re
import sys
import numpy as np
import paths16
import stats16
from pathlib import Path
from cost17 import MS, GAME, read, companion, read_json, save, sha, series
from visual17 import equivalent
from south17 import WORK, REFERENCE, RESULTS, SITES, schedule, OUT, identify
from bake17 import BASE


def sites(folder):
    trace = read(folder)[2]
    # Resolve each trace against its own immutable build and catalogue.
    saved = paths16.RESULTS, stats16.RESULTS
    try:
        paths16.RESULTS = stats16.RESULTS = folder.parent.parent
        action = companion(folder,trace,True)
    finally:
        paths16.RESULTS, stats16.RESULTS = saved
    cases = []
    for x,z,tri in SITES:
        matches = [r for r in trace if abs(r['px']-x)<.01 and abs(r['pz']-z)<.01]
        assert len(matches)==1, (folder,len(matches))
        r = matches[0]
        k = r['k']
        assert trace[k]['k']==k and r['tri']==tri and not r['screen']&1
        cases.append((trace[k-1:k+1], action['history'][k-1:k+1] if action else None))
    return cases


def same(before, after, with_actors):
    if with_actors and (not before[1] or before[1]!=after[1]):
        return False
    for a,b in zip(before[0],after[0]):
        if with_actors:
            if not equivalent(a,b):
                return False
        else:
            for field in ('x','z','eye','h','pitch','yaw','px','pz','moved','vx','vz'):
                if a[field]!=b[field]:
                    return False
        if not (np.array_equal(a['active'],b['active']) and np.array_equal(a['plan'],b['plan'])):
            return False
        if not all(a[k]==b[k] for k in ('n','cap','tri','pressure','kept')):
            return False
    return True


def marked(log, row):
    k = row['k']
    done = 'S17 done k='
    head = log.index(done+str(k-1)+' ')
    end = log.index(done+str(k)+' ',head)
    stop = log.index(done+str(k+1)+' ',end)
    assert log.count(done+str(k)+' ')==1
    current = re.search(r'done k=(\d+) tri=(\d+) wait=(\d+) service=(\d+) seq=(\d+)',log[end:stop])
    assert [int(r) for r in current.groups()]==[row[t] for t in ('k','tri','align','service','issued')]
    first = re.findall(r'microVU1: Cached Prog = \[\d+\] \[PC=([0-9a-fA-F]+)\]',log[head:end])
    repeat = re.findall(r'S17 repeat k=(\d+) n=(\d+) crc=(\d+) wait=(\d+) draw=(\d+) seq=(\d+)',log[end:stop])
    assert len(repeat)==3 and len({r[2] for r in repeat})==1
    assert [int(r[1]) for r in repeat]==[1,2,3] and all(int(r[0])==k for r in repeat)
    return dict(firstPrograms=first, repeatPrograms=log[end:stop].count('microVU1: Cached Prog'),
           crc=int(repeat[0][2]), sequences=[int(r[5]) for r in repeat],
           repeatWait=[int(r[3])/MS for r in repeat], repeatDraw=[int(r[4])/MS for r in repeat])


def play_log(folder):
    log = (folder / 'emulog.txt').read_text(errors='replace').splitlines()
    reveal = next(i for i,s in enumerate(log) if 'H9 reveal frame=' in s)
    flip = next(i for i,s in enumerate(log) if 'H10 mainToFlip=' in s)
    pc = [i for i,s in enumerate(log) if 'microVU1: Cached Prog' in s and '[PC=27e8]' in s]
    return dict(firstFlipLine=flip+1, revealLine=reveal+1, programLines=[k+1 for k in pc],
                seenBeforeFlip=any(k<flip for k in pc), seenBeforeReveal=any(k<reveal for k in pc))


def result(main, further):
    assert WORK.resolve()!=main and WORK.name=='focus17'
    checks = identify()
    assert checks==read_json(OUT/'south17-source.json')
    ref = sites(main / 'results/C17' / REFERENCE)
    refjob = read_json(main / 'results/C17' / REFERENCE / 'run.json')
    records = []
    receipts = {}
    jobs = []
    for work in [main,*further]:
        seal = read_json(work/'results/seal17.json')
        jobs.extend((work, arm, REFERENCE, disc, seal['source']) for arm,disc in
                    [('C16','base'),('C17','candidate')])
    jobs.extend((WORK,arm,label,disc,'diagnostic') for arm,label,disc in schedule())
    for work,arm,label,disc,revision in jobs:
        extra = revision=='diagnostic'
        base = main if extra else work
        m = read_json(base/'results/regenerated17.json')
        identity = (checks[arm]['elf'] if extra else
                    m['base']['C16']['sha256'] if arm=='C16' else m['programs'][arm]['elf']['sha256'])
        path = work / 'results' / arm / label
        job = read_json(path/'run.json')
        for f in ('profile','application','bios','cpu','speed','gs'):
            assert job[f]==refjob[f], (arm,label,f)
        cfg = refjob['config'].split()
        cfg[7]=label[-1]
        assert job['config'].split()==cfg and job['elf']==identity
        assert job['disc']==(m['base']['disc'] if disc=='base' else m['discs']['candidate'])['sha256']
        log = (work/'runs'/arm/label/'emulog.txt').read_text(errors='replace')
        key = revision[:10]+'/'+arm+'/'+label
        assert key not in receipts
        receipts[key]=dict(elf=job['elf'],disc=job['disc'],trace=sha(path/'H6.bin.gz'),
                           paused=log.count('(VMManager) Pausing...'),revision=revision)
        for i,test in enumerate(sites(path)):
            row = test[0][-1]
            rec = dict(test=key, arm=arm, parts=row['parts'], position=i+1,
                       matched=same(ref[i], test, label[-1]=='3'),
                       **{k:row[k] for k in ('k','px','pz','x','z','yaw','eye','tri','n','pressure',
                           'resident','submitted','decor','issued','start','done','reused','rebuilt')},
                       **{k:row[k]/MS for k in ('service','align','bake','pack','uv','send','drain','interval')},
                       outsideAlign=(row['service']-row['align'])/MS,late=row['service']>GAME*MS)
            if extra:
                rec.update(marked(log,row))
            records.append(rec)
            print(arm,label[-1],i+1,rec['k'],rec['matched'],round(rec['service'],3),round(rec['align'],3),
                  rec.get('firstPrograms'),[round(v,3) for v in rec.get('repeatWait',[])])
    boots = dict(C16b=play_log(BASE/'pad-standalone'), C17=play_log(main/'pad-standalone'),
                 tour=play_log(main/'pad-valley'))
    report = dict(orderedLogs=boots, receipts=receipts, observations=records,
                  scope='PCSX2 2.8.2. Address tags are start PCs, not hashes. Repeats time the alignment call separately.',
                  programs=checks, source=read_json(main/'results/seal17.json')['source'])
    save(OUT/'south17.json',report)
    series(OUT/'south17.csv',records)


if __name__=='__main__':
    result(Path(sys.argv[1]).resolve(),[Path(a).resolve() for a in sys.argv[2:]])
