"""Attribute crossings of the terrain limit on the same recorded scene.

Keep both directions of crossing. A wait marker is descriptive only. The
10 ms target is never relaxed, even when most time was spent in FINISH.
"""
from collections import defaultdict
import sys
import numpy as np
from cost17 import PARENT, TIMED, OUT, plan, route, at, sc, series, save, check_one, ready
from aligned17 import origin


LIMIT = 10.0
STAGES = 'service choose io publish bake pack uv send align'.split()


def streak(steps):
    if not len(steps):
        return 0
    breaks = np.flatnonzero(np.diff(steps) != 1) + 1
    return int(np.diff(np.r_[0, breaks, len(steps)]).max())


def subset(a, b, take):
    x = a[take]
    y = b[take]
    if not len(x):
        return dict(n=0)
    return dict(n=len(x), pressure=int((x[:, sc('pressure')] > 0).sum()),
            waitA=int((x[:, sc('align')] > 2).sum()), waitB=int((y[:, sc('align')] > 2).sum()),
            longest=streak(x[:, 0]), start=int(x[0, 0]), last=int(x[-1, 0]),
            meanA=float(x[:, sc('service')].mean()), meanB=float(y[:, sc('service')].mean()),
            delta={k:float((y[:, sc(k)] - x[:, sc(k)]).mean()) for k in STAGES})


def join(first, second):
    # Compare every arm on its own first admitted movement clock. Do not
    # compare just the indices of previously matched pairs, which can have
    # gaps and unequal shifts.
    trials = []
    for arm, label in (first, second):
        check_one(arm, label)
        values, tags = at(arm, label)
        start = origin(values)
        if start is None:
            return
        trials.append((values[start:], tags[start:], start))
    n = min(len(x) for x, _, _ in trials)
    compare = np.ones(n, dtype=bool)
    for x, tags, _ in trials:
        compare &= (x[:n, sc('scene')]>0) & (tags[:n, 2] != np.void(bytes(16)))
        compare &= (tags[:n] == trials[0][1][:n]).all(axis=1)
    if not compare.any():
        return
    return [(x[:n][compare], keys[:n][compare], start) for x, keys, start in trials]


def analyze(partial=False):
    pairs = {}
    repeating = {}
    timelines = defaultdict(dict)
    events = []
    for group, a, label in plan(TIMED):
        if a not in PARENT or not label.endswith('_0'):
            continue
        b = PARENT[a]
        if partial and not (ready(a, label) and ready(b, label)):
            continue
        joined = join((a,label), (b,label))
        if not joined:
            continue
        (x, tags, t1), (y, _, t2) = joined
        assert np.array_equal(x[:,0]-t1, y[:,0]-t2)
        old = x[:,sc('service')] > LIMIT
        new = y[:,sc('service')] > LIMIT
        wait = (x[:,sc('align')]>2) | (y[:,sc('align')]>2)
        masks = {'aboveBoth': old & new, 'newlyAbove': new & ~old, 'nowWithin': old & ~new,
                 'newlyAboveWithoutWait': new & ~old & ~wait}
        res = {key:subset(x, y, mask) for key, mask in masks.items()}
        for name, mask in list(masks.items())[:3]:
            for i in np.flatnonzero(mask):
                events.append(dict(group=group, label=label, state=name, kA=int(x[i,0]), kB=int(y[i,0]),
                    step=int(x[i,0]-t1), count=int(x[i,sc('tri')]), pressure=int(x[i,sc('pressure')]>0),
                    **{k+s:float(data[i,sc(k)]) for k in STAGES for s,data in [('A',x),('B',y)]}))
        pairs[label] = dict(group=group, reference=a, selected=b, shift=t2-t1,
            all=subset(x,y,np.ones(len(x),dtype=bool)), baseline=int(old.sum()), selectedCount=int(new.sum()), **res)
        assert pairs[label]['selectedCount']-pairs[label]['baseline']==res['newlyAbove']['n']-res['nowWithin']['n']
        for q in (1,2):
            if '-q'+str(q)+'_' in label:
                timelines[route(label)][q]=(x[:,0]-t1,tags,old,new,wait)
    for name, repeats in timelines.items():
        if set(repeats)!={1,2}:
            continue
        t1,g1,x1,y1,w1=repeats[1]
        t2,g2,x2,y2,w2=repeats[2]
        steps,i,j = np.intersect1d(t1,t2,assume_unique=True,return_indices=True)
        same = (g1[i]==g2[j]).all(axis=1)
        over0 = same & x1[i] & x2[j]
        over1 = same & y1[i] & y2[j]
        add = over1 & ~(x1[i] | x2[j])
        drop = over0 & ~(y1[i] | y2[j])
        repeating[name]=dict(matchedAllFour=int(same.sum()), bothAboveA=int(over0.sum()),
            bothAboveB=int(over1.sum()), newlyAboveTwice=int(add.sum()), nowWithinTwice=int(drop.sum()),
            newlyAboveTwiceWithAnyWait=int((add & (w1[i]|w2[j])).sum()), longestRepeat=streak(steps[add]),
            steps=steps[add].astype(int).tolist())
    OUT.mkdir(exist_ok=True,parents=True)
    if events:
        series(OUT/'crossings17.csv', events)
    save(OUT/'threshold17.json',dict(limit=LIMIT, pairs=pairs, repeats=repeating))
    print('Terrain pairs',len(pairs),'crossings and shared violations',len(events))
    for k,r in repeating.items():
        print(k,{f:v for f,v in r.items() if f!='steps'})


if __name__=='__main__':
    analyze('--partial' in sys.argv)
