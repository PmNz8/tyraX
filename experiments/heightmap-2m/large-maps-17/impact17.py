"""Inclusive wait accounting, terrain pressure and within-route repeats.

Derive these tables from the same raw traces as cost17.py. An event near
the same position in both repeats merits inspection. It is not proof of
causation. No sample is removed from the timing populations here.
"""
from collections import defaultdict
import sys
import numpy as np
from cost17 import (TIMED, MAIN, OUT, GAME, at, sc, plan, medium,
                    route, ready, check_one, read_json, save, series)
from aligned17 import origin


def report(rows):
    def col(k):
        return rows[:, sc(k)]
    work = col('service')
    wait = col('align')
    late = work > GAME
    miss = col('miss') > 0
    significant = wait > 2
    terrain = work > 10
    return dict(n=len(rows), serviceSum=float(work.sum()), alignSum=float(wait.sum()),
                over10=int(terrain.sum()), over10WithWait=int((terrain & significant).sum()),
                late=int(late.sum()), lateWithWait=int((late & significant).sum()),
                lost=int(col('miss').sum()), missedFrames=int(miss.sum()),
                lostWithWait=int(col('miss')[significant].sum()), incidents=int(significant.sum()),
                lateOrMiss=int((late | miss).sum()),
                lateOrMissWithWait=int(((late | miss) & significant).sum()),
                finishWaitDifference=float(np.abs(wait-col('finishWait')).max(initial=0)),
                underPressure=int((col('pressure') > 0).sum()),
                reads=int(col('reads').sum()), sectors=int(col('bytes').sum()/2048),
                installed=int(col('installed').sum()), evictions=int(col('evicts').sum()),
                blocked=int(col('block').sum()), refused=int(col('denied').sum()))


def repeats(prev, other, label, arm):
    # A shift is defined using the first accepted move, independently
    # of service time or which route has higher latency.
    origins = [origin(x) for x, _ in (prev, other)]
    if None in origins:
        return
    for i, ((x, a), (y, b)) in enumerate(((prev, other), (other, prev))):
        shift = origins[1-i] - origins[i]
        shown = x[:, sc('stage')] == 2
        event = (x[:, sc('service')] > GAME) | (x[:, sc('miss')] > 0) | (x[:, sc('align')] > 2)
        for k in np.flatnonzero(shown & event):
            p = int(k + shift)
            window = np.arange(max(0, p-3), min(len(y), p+4))
            window = window[y[window, sc('stage')] == 2]
            inscope = 0 <= p < len(y) and y[p, sc('stage')] == 2
            def same(c):
                return bool(inscope and (a[k, c] == b[p, c]).all())
            def peak(key):
                return float(y[window, sc(key)].max()) if len(window) else None
            verified_cut = (inscope and a[k,2] != np.void(bytes(16))
                            and b[p,2] != np.void(bytes(16)) and same(slice(2, 4)))
            yield dict(arm=arm, route=route(label), parts=int(label[-1]), trial=i+1, k=int(k),
                       service=float(x[k, sc('service')]), align=float(x[k, sc('align')]),
                       miss=int(x[k, sc('miss')]), offset=shift, otherK=p, inScope=int(inscope),
                       sameCamera=int(same(0)), sameRider=int(same(1)), sameGeometry=int(verified_cut),
                       sameTowns=int(same(4)),
                       otherService=float(y[p, sc('service')]) if inscope else None,
                       otherAlign=float(y[p, sc('align')]) if inscope else None,
                       maxNear=peak('service'), maxAlignNear=peak('align'), lostNear=peak('miss'))


def run(partial):
    visits = defaultdict(list)
    repeat_rows = []
    repeated = []
    tasks = set((arm, label) for _, arm, label in plan(TIMED))
    for group, arm, label in plan(TIMED):
        if partial and not ready(arm, label):
            continue
        check_one(arm, label)
        x, keys = at(arm, label)
        side = 'C16b' if medium(arm) == 'base' else 'C17'
        parts = int(label[-1])
        pops = []
        if group in MAIN and parts == 3:
            pops.append('main')
        if group in ('short', 'dvd', 'world') and parts == 3 and not label.startswith('nw-'):
            pops.append('representativeAll')
        if parts == 0:
            pops.append('terrain')
        if parts in (0, 3):
            if label.startswith('nw-'):
                pops += ['northwest-'+str(parts), route(label)+'-'+str(parts)]
            elif label.startswith('pressure'):
                pops.append('forced-'+str(parts))
            elif parts == 0:
                pops.append('terrainOther')
            if group == 'travel':
                pops.append(route(label))
        if group == 'regions':
            pops.append('regional')
        for category in pops:
            visits[category, side].append(x)
        other = label.replace('-q1_', '-q2_')
        if label == other or (arm, other) not in tasks or not ready(arm, other):
            continue
        check_one(arm, other)
        series2 = at(arm, other)
        pair = list(repeats((x, keys), series2, label, arm))
        repeat_rows.extend(pair)
        repeated.append(dict(arm=arm, label=label, repeat=other, incidents=len(pair)))

    records = {}
    dist = read_json(OUT/'distributions.json')
    for (category, side), arrays in visits.items():
        data = np.concatenate(arrays)
        shown = data[:, sc('stage')] == 2
        pressure = data[:, sc('pressure')] > 0
        stats = {name: report(data[mask]) for name, mask in (
            ('all', np.ones(len(data), bool)), ('preroll', data[:, 1] == 0),
            ('panel', data[:, 1] == 1), ('visible', shown), ('visiblePressure', shown & pressure),
            ('visibleRegular', shown & ~pressure), ('moving', shown & (data[:, sc('moved')] > 0)))}
        records.setdefault(category, {})[side] = stats
        if not partial and category in ('main', 'representativeAll', 'terrain', 'regional'):
            ref = dist[category][side]
            r = stats['visible']
            assert all(ref[k] == r[k] for k in ('n', 'over10', 'late', 'lost', 'reads'))
            assert ref['readBytes'] == 2048 * r['sectors']
            assert abs(ref['mean'] * ref['n'] - r['serviceSum']) < .00001
    if repeat_rows:
        series(OUT/'repeats17.csv', repeat_rows)
    save(OUT/'impact17.json', dict(populations=records, repeats=repeated, stepsAround=3, waitThresholdMs=2))
    print('Repeat pairs', len(repeated), 'incidents', len(repeat_rows), flush=True)
    for k in ('main', 'terrain', 'terrainOther', 'northwest-0'):
        for name, r in sorted(records.get(k, {}).items()):
            s = r['visible']
            print(k, name, *(s[f] for f in ('n', 'over10', 'late', 'lateWithWait', 'lost', 'lostWithWait')))


if __name__ == '__main__':
    run('--partial' in sys.argv)
