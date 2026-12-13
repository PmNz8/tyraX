"""Census of the close LOD radii and an independent replay of observed decisions."""
import argparse
import gzip
import struct
import numpy as np
from paths18 import DATA, RESULTS, doc, save, sha
from score18 import csvfile
from stands18 import random_bits
from measure18 import load

OUT = RESULTS / 'tables18'
LIMITS = dict(HIGH=7, MID=13, UNDER=15, TREE=21)
CODE = ['none', *(['tree'] * 7), *(['low'] * 6), *(['boulder'] * 5), *(['outcrop'] * 3), 'low']
GROUPS = ('tree', 'outcrop', 'low', 'boulder')
assert len(CODE) == 23
GROUP = np.array([0] + [GROUPS.index(g) for g in CODE[1:]], dtype='u4')
LEVEL = np.array([0, 1, 2, 8], dtype='u4')
ANCHOR = np.dtype([(k, '<f4') for k in ('x', 'y', 'z', 'size')] + [('word', '<u4'), ('flag', '<u4')])
assert ANCHOR.itemsize == 24


def radii(bits, group, bucket):
    factor = (.72 + .082 * bits) * (.88 + .00092 * bucket)
    return factor * 7, factor * 13, factor * np.where(group < 2, 21, 15)


def census(sites):
    histogram = np.zeros((len(CODE), 8, 256), dtype='i8')
    for j in range(0, 4096, 128):
        w = sites[j:j + 128]
        model = (w >> 16) & 31
        assert model.max() < len(CODE)
        y, x = np.nonzero(model)
        h = random_bits(x.astype('u4'), (y + j).astype('u4'), 0)
        code = (model[y, x] << 11) + (((w[y, x] >> 25) & 7) << 8) + ((h >> 16) & 255)
        histogram += np.bincount(code, minlength=histogram.size).reshape(histogram.shape)
    m, s, h = np.where(histogram)
    counts = histogram[m, s, h]
    group = GROUP[m]
    total = int(counts.sum())
    assert total == 7895947 and not histogram[0].sum()
    assert counts[group == 0].sum() == 3819436
    assert counts[group == 1].sum() == 212263
    by_type = {}
    detail = []

    def reduce(mask):
        result = dict(entries=int(counts[mask].sum()),levels=[])
        for values in radii(s, group, h):
            d = values[mask]
            n = counts[mask]
            order = np.argsort(d)
            sums = np.cumsum(n[order])
            # Nearest rank over occupied plots, never weighted by camera time.
            p = [float(d[order[np.searchsorted(sums, (sums[-1] * q + 99) // 100)]]) for q in (5, 50, 95)]
            result['levels'].append(dict(min=float(np.min(d)), p05=p[0], median=p[1], p95=p[2],
                                         max=float(np.max(d)), mean=float(np.average(d, weights=n))))
        return result

    for i, key in enumerate(GROUPS):
        by_type[key] = reduce(group == i)
    for i in np.unique(m):
        a = reduce(m == i)
        for k, row in enumerate(a['levels']):
            detail.append(dict(group=CODE[i], model=int(i), level=k, n=a['entries'], **row))
    assert sum(r['entries'] for r in by_type.values()) == total
    csvfile('siteLevels', detail, OUT)
    print(total, {key: (row['entries'], [round(r['median'], 3) for r in row['levels']])
                  for key, row in by_type.items()}, flush=True)
    return by_type


def read_trace(folder):
    settings = doc(folder.parent / 'build.json')['settings18']
    assert settings['MODE'] == 20 and all(settings[k] == v for k, v in LIMITS.items())
    _, _, frames, log = load(folder)
    assert not log['overflow'].any()
    with gzip.open(folder / 'H18.sites.gz') as observations:
        for index, frame in enumerate(frames):
            if not frame['witness']:
                continue
            k, n = struct.unpack('<II', observations.read(8))
            assert k == index == frame['k']
            actual = np.frombuffer(observations.read(n * 24), dtype=ANCHOR)
            assert len(actual) == n
            if frame['screen'] & 1:
                continue
            near = actual[actual['flag'] < 16]
            assert len(near) == sum(int(log[k][name]) for name in ('tree1', 'rock1', 'ground'))
            yield frame, near
        assert not observations.read(1)


def observed(sites):
    all_samples = []
    summary = []
    hard = []
    observed_rounding = []
    single_errors = 0
    # Restrict validation to standard geometry observers. The independent
    # footprint experiment deliberately moves one root or omits that plant.
    for arm, expected in [('proof18', 7), ('proofX18', 13), ('witness18', 31)]:
        sources = sorted((RESULTS / arm).glob('*/H18.sites.gz'))
        assert len(sources) == expected
        for trace in sources:
            frames = checked = differing = marginal = 0
            farthest = 0.
            for f, a in read_trace(trace.parent):
                frames += 1
                if not len(a):
                    continue
                x, y, z = (a[k].astype('f8') for k in ('x', 'y', 'z'))
                i, j = (p.astype('u4') >> 3 for p in (x, z))
                rows = sites[j, i]
                h = random_bits(i, j, 0)
                assert np.all(rows == a['word']) and np.all(rows & (31 << 16))
                assert np.all(y == (rows & 65535) / 64)
                assert np.all(x == i * 8 + 1.09375 + .1875 * (h & 31))
                assert np.all(z == j * 8 + 1.09375 + .1875 * ((h >> 5) & 31))
                g = GROUP[(rows >> 16) & 31]
                s = (rows >> 25) & 7
                assert np.max(np.abs(a['size'] - (.72 + .082 * s))) < 1e-5
                d2 = np.hypot(x - f['x'], z - f['z'])
                depth = np.hypot(d2, y - f['eye'])
                actor = np.hypot(x - f['px'], z - f['pz'])
                bounds = np.stack(radii(s, g, (h >> 16) & 255))
                choice = LEVEL[np.sum(depth >= bounds, axis=0)]
                flags = a['flag']
                assert np.isin(flags, LEVEL).all()
                error = choice != flags
                distance = np.min(np.abs(depth - bounds), axis=0)
                # visibility.hpp narrows the camera before walk18.inc computes
                # distances. This is a second independent, single-precision
                # reconstruction, not an instruction-level EE emulator.
                dx = a['x'] - np.float32(f['x'])
                dz = a['z'] - np.float32(f['z'])
                dy = a['y'] - np.float32(f['eye'])
                norm = a['size'] * (.88 + .00092 * ((h >> 16) & 255).astype('f4'))
                d3 = dx * dx + dz * dz + dy * dy
                relative = d3 * (1. / (norm * norm))
                assert relative.dtype == np.dtype('<f4')
                single = np.select([relative < 49, relative < 169,
                                    relative < np.where(g < 2, 441, 225)], [0, 1, 2], default=8)
                single_errors += int((single != flags).sum())
                for t in np.flatnonzero((distance <= .01) | (single != flags) | error):
                    j0 = np.argmin(np.abs(depth[t] - bounds[:, t]))
                    observed_rounding.append(dict(arm=arm, trial=trace.parent.name, k=f['k'],
                        x=x[t], z=z[t], y=y[t], cameraX=f['x'], cameraZ=f['z'], cameraY=f['eye'],
                        model=int((rows[t] >> 16) & 31), expected=int(choice[t]), actual=int(flags[t]),
                        single=int(single[t]), distance=depth[t], boundary=bounds[j0, t],
                        narrowed=float(np.sqrt(d3[t])), normalized2=float(relative[t])))
                checked += len(a)
                differing += int(error.sum())
                marginal += int((distance <= .01).sum())
                farthest = max(farthest, float(distance[error].max(initial=0)))
                for t in np.flatnonzero(error):
                    hard.append(dict(arm=arm, trial=trace.parent.name, k=f['k'], x=x[t], z=z[t], y=y[t],
                                     expected=int(choice[t]), actual=int(flags[t]), metres=depth[t], edge=distance[t]))
                all_samples.append(np.column_stack((g, flags, depth, d2, actor, distance, error, i + 4096 * j)))
            summary.append(dict(arm=arm, test=trace.parent.name, frames=frames, n=checked,
                                differing=differing, marginal=marginal, farthest=farthest))
        print(arm, 'observed', sum(r['n'] for r in summary), 'different', len(hard), flush=True)
    print('Single precision differences', single_errors, 'of', sum(q['n'] for q in summary))
    csvfile('levelPrecision', observed_rounding, OUT)
    csvfile('observedLevels', summary, OUT)
    if hard:
        csvfile('levelEdges', hard, OUT)
        print(hard[:5], flush=True)
    group, level, d, xz, actor, margin, diff, sid = np.vstack(all_samples).T
    assert len(d) == sum(r['n'] for r in summary) and len(hard) == diff.sum()
    result = []
    for i, kind in enumerate(GROUPS):
        for k in LEVEL:
            index = (group == i) & (level == k)
            if not index.any():
                continue
            row = dict(group=kind, level=int(k), n=int(index.sum()), sites=len(np.unique(sid[index])),
                       marginal=int(np.sum(margin[index] <= .01)), differing=int(diff[index].sum()))
            for suffix, values in [('3D', d), ('XZ', xz), ('ActorXZ', actor)]:
                q = np.percentile(values[index], [0, 5, 50, 95, 100])
                for name, value in zip(['min', 'p05', 'median', 'p95', 'max'], q):
                    row[name + suffix] = float(value)
            result.append(row)
    csvfile('levelsByType', result, OUT)
    assert single_errors == 0
    return dict(observed=result, traces=len(summary), frames=sum(r['frames'] for r in summary), submissions=len(d),
                sites=len(np.unique(sid)), differing=len(hard), marginal=int((margin <= .01).sum()),
                maxErrorMargin=float(margin[diff > 0].max(initial=0)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--census', action='store_true', help='Read only the regenerated world')
    options = parser.parse_args()
    source = DATA / 'draft6/sites.bin'
    assert sha(source) == '19ebee0ca4441c4ca710ea8f39ecea153a795ad922d7526d79a7c0a1a8cfbcb7'
    sites = np.memmap(source, dtype='<u4', mode='r').reshape(4096, 4096)
    result = census(sites)
    save(OUT / 'thresholds18.json', result)
    if not options.census:
        test = observed(sites)
        print({k: v for k, v in test.items() if k != 'observed'})
        save(OUT / 'checkedLevels.json', test)
        assert test['maxErrorMargin'] <= .01


if __name__ == '__main__':
    main()
