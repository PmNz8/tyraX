"""Export audited measurements without local names, assets or emulator paths.

Run after score18, quality18, ledger18, missing18 and animation18. Never make
a new performance run conditional on reproducing the exact old service times.
"""
import csv
import math
import re
from paths18 import RESULTS, doc, save, entry
from score18 import OUT, csvfile

SUMMARY = ('n mean p95 p99 peak late lost over10 pressure blocked denied reads '
           'readBytes installs evicts intervalP99 intervalMax alignMean alignP99 '
           'alignMax nMax bytesGSMax').split()
GROUPS = ('terrain full main historicalRepresentatives representative representative-paired '
          'full-paired full-aligned group-world group-travel group-dvd group-return group-load '
          'group-rim group-canopy group-biomes limitHousesAndTrees').split()
TALLY = ('n late lost over10 pressure blocked denied reads readBytes installs evicts').split()


def read(name):
    with (OUT / (name + '.csv')).open(encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def select(record, fields):
    return {field: record[field] for field in fields}


def numeric(tree):
    if isinstance(tree, dict):
        for key, value in tree.items():
            assert re.fullmatch(r'[A-Za-z0-9._-]+', key), key
            numeric(value)
    elif tree is not None:
        assert type(tree) in (float, int, bool) and math.isfinite(tree), tree
    return tree


def timed():
    when = doc(OUT / 'time.json')
    used = {}
    for key in GROUPS:
        used[key] = {side: numeric(select(when[key][side], SUMMARY))
                     for side in ('C17c', 'H18') if side in when[key]}
    runs = {(r['arm'], r['test']): r for r in read('receipts')}
    twins = read('pairs')
    rows = []
    for r in read('all'):
        if r['pop'] != 'visible':
            continue
        receipt = runs[r['arm'], r['test']]
        common = 'group edition arm test parts'.split()
        assert select(r, common) == select(receipt, common)
        assert r['parts'] in ('0', '3') and r['edition'] in ('C17c', 'H18')
        ids = select(r, common)
        for word in ids.values():
            assert re.fullmatch(r'[A-Za-z0-9_-]+', word), word
        traces = select(receipt, ('disc', 'elf', 'trace'))
        for code in traces.values():
            assert re.fullmatch('[a-f0-9]{64}', code), code
        values = {k: (int(r[k]) if k in TALLY else float(r[k])) for k in SUMMARY}
        rows.append(dict(**ids, **numeric(values), **traces))
    assert len(rows) == len(runs) == 2 * len(twins)
    assert {(p['arm'], p['label']) for p in twins} | {
        (p['reference'], p['label']) for p in twins} == set(runs)
    for name, part in [('full', '3'), ('terrain', '0')]:
        for side in ('C17c', 'H18'):
            series = [r for r in rows if r['parts'] == part and r['edition'] == side]
            totals = used[name][side]
            for k in TALLY:
                assert sum(r[k] for r in series) == totals[k], (name, side, k)
            assert max(r['peak'] for r in series) == totals['peak']
            mean = sum(r['n'] * r['mean'] for r in series) / totals['n']
            assert math.isclose(mean, totals['mean'], abs_tol=1.e-9)
    csvfile('optical18', rows)
    restored = read('optical18')
    assert len(restored) == len(rows)
    return dict(pairs=len(twins), visible=used, routeTable=entry(OUT / 'optical18.csv'))


def quality():
    q = doc(OUT / 'quality.json')
    details = []
    for bad in q['exceptions']:
        match = select(bad, ('arm', 'test'))
        assert all(re.fullmatch(r'[A-Za-z0-9_-]+', name) for name in match.values())
        details.append(dict(**match, **numeric(select(bad, ('correct', 'hits', 'failed')))))
    return dict(checked=q['checked'], exceptions=details,
                terrain=numeric(q['mesh']), attributes=numeric(q['shading']),
                houseChecks=numeric(select(q['town'], ('unique', 'blocked', 'exposed', 'inFrameMisses',
                                                       'terrainOccluded', 'unresolved', 'switches', 'returnVisits'))),
                coarsePages=numeric(doc(OUT / 'missing.json')))


def ordinary():
    # The standard disc suite supplies the long run and two return journeys.
    # Additional owner-side pad tests have separate evidence.
    d = doc(RESULTS / 'dvd18/session.json')
    data = {}
    for case in ('long', 'play18-1', 'play18-2'):
        q = d[case]
        p = q['pad']
        assert p['hostLimited']
        v = select(q, ('n', 'late', 'lost', 'read', 'install', 'stale', 'invalid', 'maxHeap',
                       'maxDepth', 'maxServiceMs', 'entryToRevealMs', 'tailToLastPad'))
        v.update(select(p, ('requested', 'movedAsRequested', 'directionalHolds', 'failedPosts')))
        v.update(select(q['axes'], ('checked', 'mismatched')))
        data[case] = numeric(v)
    return data


def main():
    memory = doc(OUT / 'memory.json')
    extended = doc(OUT / 'mixing.json')
    comparisons = select(extended, ('full-paired', 'full-aligned', 'main-paired',
                                    'main-aligned', 'representative-paired'))
    summary = dict(timing=timed(), geometry=quality(), ordinary=ordinary(),
                   memory=numeric(memory['totals']), matchedHistory=numeric(comparisons))
    result = OUT / 'qualification18.json'
    save(result, summary)
    print('Optical pairs', summary['timing']['pairs'], summary['timing']['routeTable'])
    print('Current qualification', entry(result))


if __name__ == '__main__':
    main()
