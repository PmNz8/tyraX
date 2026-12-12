"""Repeat promising transfer trials with fresh control guests and no readback."""
import sys
import numpy as np
from riseprobe17 import check, check_one, offsets, aggregate, at, save, RESULTS, WORK, manifest
from transfers17 import read_json, brief, GROUPS, sha

LABELS=[s+'-q2_10_1_0' for s in ('nw-20','nw-40','speed20','speed40')]
LABELS+=[s+'-q2_10_1_3' for s in ('nw-40','speed40','speed20')]
CONTROL='C17'


def series(names):
    previous=read_json(RESULTS/'tables/transfers17.json')
    assert set(previous)==set(GROUPS)
    assert names and all(previous[k]['worthwhileByTiming'] for k in names)
    arms=[CONTROL]+[GROUPS[n][0]+'NW' for n in names]
    assert len(set(arms))==len(arms)
    assert sha(WORK/'candidate.iso')==manifest()['discs']['candidate']['sha256']
    for arm in arms:
        digest=sha(WORK/'builds'/arm/'H6.elf')
        assert digest==read_json(RESULTS/arm/'build.json')['elf']
        assert digest==next(r['programs'][arm] for r in previous.values() if arm in r['programs'])
    return arms


def acquire(arms):
    for i,label in enumerate(LABELS):
        first=i%len(arms)
        for arm in arms[first:]+arms[:first]:check(arm,label)


def verify(arms):
    cases={}
    pauses=[]
    paired={a:[] for a in arms[1:]}
    for label in LABELS:
        visits=[check_one(a,label) for a in arms]
        for trait in ('config','profile','application','firmware','disc'):
            assert all(v[trait]==visits[0][trait] for v in visits)
        record={}
        for arm in arms:
            rec=read_json(RESULTS/arm/label/'run.json')
            assert rec['elf']==read_json(RESULTS/arm/'build.json')['elf']
            assert rec['disc']==manifest()['discs']['candidate']['sha256']
            log=(WORK/'runs'/arm/label/'emulog.txt').read_text(errors='replace')
            if '(VMManager) Pausing...' in log:pauses.append(arm+'/'+label)
            x=at(arm,label)[0]
            record[arm]={'all':brief(aggregate(x[x[:,1]==2]))}
            if arm==CONTROL:continue
            u,v,match,_,meta=offsets(CONTROL,arm,label)
            assert match.any()
            record[arm].update(match=meta,before=brief(aggregate(u[match])),after=brief(aggregate(v[match])))
            if label.startswith('nw-') and label.endswith('_0'):paired[arm].append((u[match],v[match]))
            print(label,arm,int(match.sum()),*[round(record[arm][k][v],4)
                  for v in ('mean','p99','over10','late','lost') for k in ('before','after')])
        cases[label]=record
    pooled={}
    for arm,trials in paired.items():
        assert len(trials)==2
        pooled[arm]=[brief(aggregate(np.concatenate([t[i] for t in trials]))) for i in range(2)]
        print('NW terrain',arm,[(r['n'],r['over10'],r['p99']) for r in pooled[arm]])
    save(RESULTS/'tables/confirm_move17.json',dict(arms=arms,cases=cases,pooled=pooled,paused=pauses))


if __name__=='__main__':
    group=series(sys.argv[2:])
    if sys.argv[1]=='acquire':acquire(group)
    elif sys.argv[1]=='verify':verify(group)
    else:raise SystemExit('Specify acquire or verify and one or more eligible trials')
