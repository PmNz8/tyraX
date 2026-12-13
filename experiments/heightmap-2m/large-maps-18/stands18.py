"""Audit far group summaries independently from the finished DVD.

The previous audit validates heights, checksums, bounds and individual sites.
Here the input is the e2 payload read back from ISO, with independent block
reductions against all e4 to e6 records, including the empty ones.
"""
import numpy as np
from paths18 import DATA, WORK, RESULTS, doc, save, digest


def read_levels():
    path = WORK / 'candidate.iso'
    extent = doc(path.with_suffix('.json'))['files']['PAGES.BIN']
    out = {}
    sector = 0
    with path.open('rb') as dvd:
        for level in range(7):
            side = 256 >> level
            sectors = 17 if level in (2, 4, 5, 6) else 9
            size = side * side * sectors * 2048
            if sectors == 17:
                dvd.seek((extent['lba'] + sector) * 2048)
                lines = np.fromfile(dvd, '<u4', size // 4).reshape(side, side, -1)
                keys = (level << 24) + (np.arange(side)[:, None] << 12) + np.arange(side)
                assert np.array_equal(lines[:, :, 2], keys)
                records = lines[:, :, 4608:].reshape(side, side, 64, 64)
                out[level] = records.transpose(0, 2, 1, 3).reshape(side * 64, side * 64)
            sector += size // 2048
        assert sector * 2048 == extent['bytes']
    return out


def exclusion(metres):
    # There are eight possible group centres in each direction per block.
    # Work directly on that grid, whose steps are multiples of two metres.
    step = metres // 8
    side = 32768 // step
    protected = np.zeros((side, side), dtype=bool)
    for line in (DATA / 'draft6/clear.txt').read_text().splitlines():
        flag, x, z, u, v, w = map(np.float32, line.split())
        r = (w if flag else np.float32(0)) + np.float32(10.85)
        if metres >= 64:
            r = max(r, np.float32(56))
        def axis(a, b):
            lo = max(0, int((min(a, b) - r) / step) - 1)
            hi = min(side, int((max(a, b) + r) / step) + 2)
            return slice(lo, hi), (np.arange(lo, hi, dtype='f') + .5) * step - a
        sx, dx = axis(x, u)
        sz, dz = axis(z, v)
        dz = dz[:, None]
        if flag:
            a = u - x
            b = v - z
            t = np.clip((dx * a + dz * b) / (a * a + b * b + np.float32(.00001)), 0, 1)
            dx = dx - t * a
            dz = dz - t * b
        else:
            dx = dx - np.clip(dx, 0, u - x)
            dz = dz - np.clip(dz, 0, v - z)
        protected[sz, sx] |= dx * dx + dz * dz < r * r
    return protected


def transitions(group):
    # Compare neighbours crossing an actual page edge to all others.
    result = {}
    for key, matrix in [('x', group), ('z', group.T)]:
        jump = matrix[:, :-1] != matrix[:, 1:]
        edge = np.arange(1, matrix.shape[1]) % 64 == 0
        result[key] = {}
        for label, region in [('edge', edge), ('inside', ~edge)]:
            j = jump[:, region]
            result[key][label] = dict(total=j.size, changed=int(j.sum()))
        columns = jump.sum(axis=0)
        # Compare equally many crossings under 64 different alignments of
        # the grid. Avoid a wraparound seam at the actual map perimeter.
        starts = np.flatnonzero(edge)
        shifted = columns[starts[:, None] + np.arange(-32, 32)].sum(axis=0)
        assert shifted[32] == result[key]['edge']['changed']
        result[key]['phase'] = dict(min=int(shifted.min()), median=float(np.median(shifted)),
                                    max=int(shifted.max()), below=int((shifted < shifted[32]).sum()),
                                    equal=int((shifted == shifted[32]).sum()))
    return result


def random_bits(x, z, k):
    mask = 0xffffffff
    word = x * np.uint32(0x9e3779b1) + z * np.uint32(0x8da6b343)
    word += np.uint32((0xa24baed5 * k + 0x9d8b27a1) & mask)
    for shift, factor in [(16, 0x7feb352d), (15, 0x846ca68b)]:
        word = (word ^ (word >> shift)) * np.uint32(factor)
    return word ^ (word >> 16)


def origin(i, n, which, take_tree, population, reduce):
    z, x = np.indices(which.shape, dtype=np.uint32)
    z += np.uint32(i * n)
    bits = random_bits(x, z, 0)
    # Sum offsets in 1/32 m units. Integer sums divide exactly in float.
    live = np.where(take_tree.repeat(n, 0).repeat(n, 1), which < 4, (which == 4) | (which == 5))
    u = reduce(((x % n) * 256 + 35 + (bits & 31) * 6) * live)
    v = reduce(((z % n) * 256 + 35 + ((bits >> 5) & 31) * 6) * live)
    j, k = np.indices(population.shape, dtype=np.uint32)
    j += np.uint32(i)
    inverse = np.float32(1) / np.maximum(1, population).astype('f')
    spread = np.select([population >= 5, population > 1], [4.7, 2.], default=0.).astype('f')
    def axis(coord, salt):
        h = random_bits(k, j, salt + n * 8)
        phase = (h >> 8).astype('f') * np.float32(2**-24) - np.float32(.5)
        vector = coord.astype('f') * inverse / np.float32(n * 32) + phase * spread
        return np.clip(vector.astype(np.int32), 0, 7)
    return axis(u, 7), axis(v, 13)


def compare(sites, packed, level):
    n = 1 << (level - 2)
    span = n * 8
    side = 4096 // n
    assert packed.shape == (side, side)
    allowed = ~exclusion(span)
    zz, xx = np.nonzero(packed)
    centres = packed[zz, xx]
    col = 8 * xx + ((centres >> 12) & 7)
    row = 8 * zz + ((centres >> 15) & 7)
    assert allowed[row, col].all()
    all_free = allowed.reshape(side, 8, side, 8).all(axis=(1, 3))
    some_free = allowed.reshape(side, 8, side, 8).any(axis=(1, 3))
    radius = {32: 2, 64: 3, 128: 5}[span]
    # Indices 0 to 3 group the seven source silhouettes. Only spires
    # and cliffs compete for far coverage. The lower ledge is omitted.
    kinds = np.full(32, 6, 'u1')
    kinds[1:8] = [2, 0, 0, 1, 1, 3, 0]
    kinds[19:21] = [5, 4]
    summary = dict(span=span, blocks=packed.size, occupied=len(zz))
    def add(key, count):
        summary[key] = summary.get(key, 0) + int(count)
    # Smaller strips bound the temporary working set of the independent pass.
    for i in range(0, side, 64):
        w = sites[i*n:(i+64)*n]
        p = packed[i:i+64]
        active = p != 0
        which = kinds[(w >> 16) & 31]
        def reduce(values):
            return values.reshape(64, n, side, n).sum(axis=(1, 3), dtype=np.int32)
        by_kind = np.stack([reduce(which == index) for index in range(6)])
        trees = by_kind[:4].sum(axis=0)
        rocks = by_kind[4:].sum(axis=0)
        take_tree = trees >= rocks
        tall = which < 4
        stone = (which >= 4) & (which < 6)
        population = np.maximum(rocks, trees)
        best = np.where(take_tree, by_kind[:4].argmax(axis=0), by_kind[4:].argmax(axis=0) + 4)
        assert np.all(~active | (population > 0))
        assert np.array_equal((p[active] >> 21) & 7, best[active])
        represented = population[active].astype(np.int32)
        encoded = ((p[active] >> 24) & 63).astype(np.int32)
        units = 4 if span == 128 else 1
        expected = (represented + units - 1) // units
        assert np.array_equal(encoded, np.minimum(63, expected))
        reciprocal = np.float32(1) / represented.astype('f')
        for shift, in_max, output, out_max in [(21, 15, 18, 7), (25, 7, 30, 3)]:
            old = (w >> shift) & in_max
            total = np.where(take_tree, reduce(tall * old), reduce(stone * old))
            raw = total[active].astype('f') * reciprocal * np.float32(out_max / in_max)
            target = (raw + np.float32(.5)).astype(np.int32)
            assert np.array_equal((p[active] >> output) & out_max, target)
        suppressed = ~active & (population > 0)
        assert not np.any(suppressed & all_free[i:i+64])
        u, v = origin(i, n, which, take_tree, population, reduce)
        dx = np.abs(((p >> 12) & 7).astype(np.int32) - u)
        dz = np.abs(((p >> 15) & 7).astype(np.int32) - v)
        assert np.all(~active | (np.maximum(dx, dz) <= radius))
        add('recentred', (active & (dx + dz > 0)).sum())
        add('atSearchRadius', (active & (np.maximum(dx, dz) == radius)).sum())
        for j, k in zip(*np.nonzero(suppressed)):
            box = allowed[(i+j)*8:(i+j+1)*8, k*8:(k+1)*8]
            x0, y0 = u[j, k], v[j, k]
            assert not box[max(0, y0-radius):y0+radius+1, max(0, x0-radius):x0+radius+1].any()
        add('blocked', suppressed.sum())
        add('fullyBlocked', (suppressed & ~some_free[i:i+64]).sum())
        add('mixed', ((trees > 0) & (rocks > 0)).sum())
        add('treeGroups', (active & take_tree).sum())
        add('rockGroups', (active & ~take_tree).sum())
        add('single', (represented == 1).sum())
        add('clipped', (expected > 63).sum())
        add('trees', trees.sum())
        add('rocks', rocks.sum())
        add('treesInChosenGroups', trees[active & take_tree].sum())
        add('rocksInChosenGroups', rocks[active & ~take_tree].sum())
        add('roundUp', (encoded * units > represented).sum())
        add('roundDown', (encoded * units < represented).sum())
        changed = np.digitize(represented, [2, 5, 10]) != np.digitize(encoded * units, [2, 5, 10])
        assert np.all(np.isin(represented[changed], [1, 9]))
        add('changedClass', changed.sum())
        for prefix, mask in [('tree', take_tree[active]), ('rock', ~take_tree[active])]:
            add(prefix + 'Units', represented[mask].sum())
            add(prefix + 'Decoded', (encoded[mask] * units).sum())
            for count in (1, 9):
                add(prefix + str(count), (changed & mask & (represented == count)).sum())
        if span == 128:
            gap = np.minimum(encoded * units, 60) - np.minimum(represented, 60)
            add('denserDissolve', ((gap > 0) & take_tree[active]).sum())
            add('dissolveDelta', gap[take_tree[active]].sum())
    assert summary['trees'] == 3819436
    assert summary['occupied'] == summary['treeGroups'] + summary['rockGroups']
    assert summary['changedClass'] == sum(summary[p + str(k)] for p in ['tree', 'rock'] for k in (1, 9))
    summary['edges'] = transitions(np.where(packed == 0, 0, np.where(((packed >> 21) & 7) < 4, 1, 2)))
    return summary


def main():
    data = read_levels()
    actual = digest(data[2].tobytes())
    assert actual == digest((DATA / 'draft6/sites.bin').read_bytes())
    proof = dict(e2=actual)
    for level in (4, 5, 6):
        result = compare(data[2], data[level], level)
        proof[str(level)] = result
        print(level, {k: v for k, v in result.items() if k != 'edges'}, flush=True)
    save(RESULTS / 'tables18/standsFull.json', proof)


if __name__ == '__main__':
    main()
