"""Supplementary checks for the hidden cross-fade from the previous dragon clip.

The standard timing signature records the current clip, sample and phase.
It cannot distinguish a different incoming pose during the 180 ms transition.
Retain all original measurements. Report both filters for both alignments.
"""
from collections import defaultdict
import numpy as np
from paths18 import RESULTS, save, doc
from score18 import OUT, cases, names, sc, at, aligned17, prior, runs, csvfile, quant


def history(rows):
    # A symbolic tree holds all interpolation inputs, including the saved
    # local pose if another transition began while a blend was in flight.
    previous = last = old = None
    fade = 0.
    states = []
    for r in rows:
        clip = r['clip']
        if previous is not None and clip != previous:
            old, fade = last, .18
        previous = clip
        inherited = (old, fade) if fade > 0 else None
        last = (clip, r['sample'], r['phase'], inherited)
        states.append(inherited)
        fade = max(0., fade - r['dt'])
    return states


def indices(a, b, label):
    x, p = at(a, label)
    y, q = at(b, label)
    ar, br = (prior.read(RESULTS / arm / label)[2] for arm in (a, b))
    assert len(ar) == len(x) and len(br) == len(y)
    aa, bb = history(ar), history(br)
    zero = np.void(bytes(16))
    for mode, i, j in (('paired', 0, 0), ('aligned', aligned17.origin(x), aligned17.origin(y))):
        if i is None or j is None:
            continue
        n = min(len(x) - i, len(y) - j)
        ix = np.arange(n) + i
        iy = np.arange(n) + j
        both = (x[ix, 2] == 1) & (y[iy, 2] == 1)
        valid = both & (p[ix, 2] != zero) & (p[ix] == q[iy]).all(axis=1)
        ix, iy = ix[valid], iy[valid]
        same = np.array([aa[u] == bb[v] for u, v in zip(ix, iy, strict=True)], dtype=bool)
        yield mode, x, y, ar, br, aa, bb, ix, iy, same


def input_source(s, prefix):
    if s is None:
        return {prefix + 'Active': 0}
    prev, fade = s
    return {prefix + 'Active': 1, prefix + 'Mix': fade / .18, prefix + 'Clip': prev[0],
            prefix + 'Sample': prev[1], prefix + 'Phase': prev[2], prefix + 'Nested': int(prev[3] is not None)}


def run():
    data = defaultdict(list)
    totals = defaultdict(int)
    old = doc(OUT / 'time.json')
    summary, different = [], []
    for g, b, label in cases(runs.TIMED):
        a = runs.PAIRS.get(b)
        if not a or not label.endswith('_3'):
            continue
        for mode, x, y, ar, br, aa, bb, ix, iy, same in indices(a, b, label):
            task = dict(group=g, control=a, candidate=b, test=label, mode=mode)
            summary.append(dict(**task, standard=len(ix), history=int(same.sum()),
                blendingA=sum(aa[i] is not None for i in ix), blendingB=sum(bb[j] is not None for j in iy)))
            for i, j in zip(ix[~same], iy[~same], strict=True):
                u, v = ar[i], br[j]
                assert all(u[k] == v[k] for k in ('clip', 'phase', 'sample', 'actorY', 'dt', 'px', 'pz', 'h'))
                different.append(dict(**task, kA=u['k'], kB=v['k'], clip=u['clip'], phase=u['phase'], sample=u['sample'],
                    actorY=u['actorY'], height=u['h'], **input_source(aa[i], 'oldA'), **input_source(bb[j], 'oldB')))
            for group in names(g, label):
                key = group + '-' + mode
                if key not in old:
                    continue
                totals[key] += len(ix)
                if same.any():
                    data[key].append((x[ix[same]][:, [sc('service'), sc('miss')]], y[iy[same]][:, [sc('service'), sc('miss')]]))
    result = {}
    for key, items in data.items():
        a, b = [np.concatenate(seq) for seq in zip(*items, strict=True)]
        assert totals[key] == old[key]['H18']['n'] == old[key]['C17c']['n']
        def stats(t):
            return dict(**quant(t[:, 0]), lost=int(t[:, 1].sum()), late=int((t[:, 0] > prior.GAME).sum()))
        result[key] = dict(n=len(a), standard=totals[key], C17c=stats(a), H18=stats(b),
                           difference=quant(b[:, 0] - a[:, 0]))
    csvfile('mixing', summary)
    csvfile('otherPose', different)
    save(OUT / 'mixing.json', result)
    for k in ('full-paired', 'full-aligned', 'main-paired', 'main-aligned', 'representative-paired', 'representative-aligned'):
        print(k, result[k]['standard'], result[k]['n'], result[k]['difference'], flush=True)


if __name__ == '__main__':
    run()
