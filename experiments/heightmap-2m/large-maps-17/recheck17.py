"""Independent confirmation set from a fresh second full rebuild.

Keep separate from the original timing matrix. All choices are fixed before
this run. Include both members of the four pairs affected by host pauses on the
earlier C17b screen and investigate the waits seen at two map edges.
"""
import sys
from pathlib import Path
import numpy as np
from matrix17 import PARENT, TIMED, plan, WORK, RESULTS, medium, run17, ready
from cost17 import check_one, read_json, OUT, aggregate, sc, at, save, GAME, series
from aligned17 import origin
from impact17 import repeats

SHORT = [f'speed{speed}-q{q}_10_1_{part}' for speed in (20,40) for q in (1,2) for part in (0,3)]
LABELS = SHORT + [
    'ridge-q1_10_1_3', 'cornerband-q1_10_1_3', 'soar-q1_10_1_1', 'bob-q1_10_1_1',
    'highorbit-q1_10_1_0', 'highorbit-q1_10_1_3', 'south-40-q1_10_1_3', 'north-20-q1_10_1_3',
    'nw-40-q1_10_1_3', 'nw-40-q1_10_1_0',
]


def schedule():
    jobs=[(a,l) for _,a,l in plan(TIMED) if l in LABELS]
    assert len(set(jobs))==len(jobs)==len(LABELS)*2
    return jobs


def acquire(prior):
    assert prior!=WORK.resolve()
    assert read_json(prior/'results/seal17.json')==read_json(RESULTS/'seal17.json')
    assert read_json(prior/'results/host-tools17.json')==read_json(RESULTS/'host-tools17.json')
    for n,(arm,label) in enumerate(schedule(),1):
        if not ready(arm,label):
            print('Confirmation',n,len(schedule()),arm,label,flush=True)
            run17.job(medium(arm),arm,label)
        assert ready(arm,label)


def brief(x):
    keys='n mean p95 p99 peak late lost over10 pressure reads readBytes overAlignment2'.split()
    if not len(x):return dict(n=0)
    base=aggregate(x)
    return {k:base[k] for k in keys}


def align4(trials):
    positions=[origin(x) for x,_ in trials]
    if None in positions:
        positions=[0]*4
    n=min(len(x)-i for i,(x,_) in zip(positions,trials))
    data=[(x[i:i+n],tags[i:i+n]) for i,(x,tags) in zip(positions,trials)]
    match=np.ones(n,dtype=bool)
    for x,tags in data:
        match&=(x[:,1]==2)&(tags[:,2]!=np.void(bytes(16)))&(tags==data[0][1]).all(axis=1)
    summary={}
    for c,threshold in [('over10',10.),('late',GAME)]:
        a,b,u,v=[x[match,sc('service')]>threshold for x,_ in data]
        summary[c]=dict(bothA=int((a&u).sum()),bothB=int((b&v).sum()),
            higherTwice=int((b&v&~a&~u).sum()),lowerTwice=int((a&u&~b&~v).sum()))
    return dict(n=int(match.sum()),starts=positions,**summary)


def measure(prior):
    assert prior!=WORK.resolve()
    tables=prior/'results/tables'
    data={}
    episodes=[]
    receipts={}
    for arm,label in schedule():
        a=read_json(tables/'steps'/arm/(label+'.json'))
        b=check_one(arm,label)
        for key in ('profile','application','firmware','elf','disc','config'):
            assert a[key]==b[key],(key,arm,label)
        with np.load(tables/'steps'/arm/(label+'.npz'),allow_pickle=False) as src:
            original=src['data'],src['keys']
        second=at(arm,label)
        data[arm,label]=original,second
        values=second[0]
        events=list(repeats(original,second,label,arm))
        for t in events:
            if not (t['service']>GAME or t['miss']):continue
            episodes.append(dict(label=label,**t))
        log=(WORK/'runs'/arm/label/'emulog.txt').read_text(errors='replace')
        receipts[arm+'/'+label]=dict(trace=b['trace'],firstTrace=a['trace'],
            paused=log.count('(VMManager) Pausing...'),visible=brief(values[values[:,1]==2]))
    matched={}
    for arm,label in schedule():
        if arm not in PARENT:continue
        a,b=data[arm,label],data[PARENT[arm],label]
        matched[label]=align4((a[0],b[0],a[1],b[1]))
    result=dict(jobs=len(receipts),receipts=receipts,matched=matched,
                pacing=read_json(RESULTS/'tour17/summary.json')['pacing'],
                overlappingEvents=[r for r in episodes if r['sameCamera'] and r['sameRider'] and
                    r['sameGeometry'] and r['sameTowns'] and (r['maxNear']>GAME or r['lostNear'])])
    if episodes:series(OUT/'confirmation-events.csv',episodes)
    save(OUT/'confirmation.json',result)
    print('Checks',len(receipts),'pauses',sum(v['paused'] for v in receipts.values()),
          'events',len(episodes),'overlap',len(result['overlappingEvents']),flush=True)
    for label in ('south-40-q1_10_1_3','north-20-q1_10_1_3','highorbit-q1_10_1_0','nw-40-q1_10_1_0'):
        print(label,matched[label])


if __name__=='__main__':
    prior=Path(sys.argv[1]).resolve()
    for op in sys.argv[2:] or ['acquire','measure']:
        if op=='acquire':acquire(prior)
        elif op=='measure':measure(prior)
        else:raise ValueError(op)
