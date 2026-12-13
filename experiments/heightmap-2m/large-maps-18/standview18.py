"""Sensitivity of the far silhouettes to rounding. Uses recorded EE views.

This projects two unoccluded rectangular envelopes per e6 block. It is not
a PS2 image measurement. No sprite rejection, texture, fog, terrain depth
or visibility is inferred from this diagnostic.
"""
from pathlib import Path
import numpy as np
from paths18 import DATA, RESULTS, save
from stands18 import read_levels, random_bits

F = 224 * 3**.5
POSE = np.dtype([('step', '<u4'), ('n', '<u4'), ('x', '<f4'), ('y', '<f4'),
                 ('z', '<f4'), ('yaw', '<f4'), ('pitch', '<f4'), ('slots', '<u4', 51)])
assert POSE.itemsize == 232


def subset():
    data = read_levels()
    shape = (data[2] >> 16) & 31
    def totals(mask):
        return mask.reshape(256, 16, 256, 16).sum(axis=(1, 3), dtype=np.int32)
    count = np.maximum(totals((shape >= 1) & (shape < 8)), totals((shape == 19) | (shape == 20)))
    packed = data[6]
    z, x = np.nonzero(((count == 1) | (count == 9)) & (packed != 0))
    p = packed[z, x]
    n = count[z, x]
    h = random_bits(x.astype('u4'), z.astype('u4'), 6)
    key = (6 << 24) | ((x >> 6) << 12) | (z >> 6)
    kind = (p >> 21) & 7
    rock = kind >= 4
    u = 128*x + ((p >> 12) & 7)*16 + 8
    v = 128*z + ((p >> 15) & 7)*16 + 8
    y = (p & 4095) * .25 - rock * 3.2
    raw = ((p >> 24) & 63) * 4
    assert len(n) == 2801 and (raw == n+3).all()
    art = DATA / 'atlas10/library.bin'
    tiles = np.fromfile(art, '<f4', 107*8,
                        offset=64+512*512+131072+2048+((34*24+63)//64)*64).reshape(-1, 8)
    def box(c):
        ref = tiles[76 + 4*kind + np.digitize(c, [2, 5, 10])]
        patch = .86 + .00112*(h >> 24)
        stem = (.78 + (p >> 30)*.147) * patch
        size = np.where(rock | (c < 2), stem, stem * 1.02 * 1.24)
        canopy = np.where(c < 5, 1.28, np.where(c < 10, 1.5, 3.37))
        width = np.where(rock, stem * np.where(c < 3, 1., 1.04),
                         np.where(c < 2, stem / patch, canopy * patch * .82 * .89))
        assert np.all(ref[:, 4] == -ref[:, 6])
        return (ref[:, 6] * width, ref[:, 5] * size, ref[:, 7] * size)
    a, b = box(raw), box(n)
    # Use the same margin as missing18. Test the larger of the two rectangles.
    alpha = 39.5/128 - .002
    near = 1020 * (.78 + .001727*(h >> 24)) * ((2.21 + alpha)/2.68)**.5
    far = 3420 * (.77 + .21 * raw/60 + .00028*((h >> 8) & 255)) * (1 - alpha/1.35)**.5
    far = np.where(rock, np.minimum(far, 1870 * (1-alpha/2.4)**.5), far)
    rows, dz, dx = np.nonzero(((shape > 0) & (shape < 8)).reshape(256,16,256,16).transpose(0,2,1,3)[z, x])
    take = ((n == 9) & ~rock)[rows]
    cells = rows[take]
    ax = (x[cells] * 16 + dx[take]).astype('u4')
    az = (z[cells] * 16 + dz[take]).astype('u4')
    keys = random_bits(ax, az, 0)
    offset = lambda bits: 1.09375 + (bits & 31)*.1875
    centres = {}
    for axis, coords in [('ax', ax*8 + offset(keys)), ('az', az*8 + offset(keys >> 5))]:
        centres[axis] = np.zeros((len(p), 9))
        centres[axis][np.unique(cells)] = coords.reshape(-1, 9)
    centres['ay'] = np.zeros((len(p), 9))
    centres['ay'][np.unique(cells)] = ((data[2][az, ax] & 65535) / 64).reshape(-1, 9)
    assert len(cells) == 679*9
    return dict(**centres, shapeA=a[0], shapeB=b[0], x=u, y=y, z=v, key=key,
                category=rock.astype('i4')*2+(n == 9),
                lo=near**2, hi=far**2, right=np.maximum(a[0], b[0]), base=np.minimum(a[1], b[1]),
                top=np.maximum(a[2], b[2]), widthGain=2*(a[0]-b[0]), i=x, j=z)


def replay(src, frames):
    # A rectangle may overlap several pages, but ownership is by anchor.
    # Preserve the frame's true residency before estimating its extent.
    size = len(frames)
    lower = lambda k: frames[k].min()-2700.
    upper = lambda k: frames[k].max()+2700.
    keep = (src['x'] >= lower('x')) & (src['x'] <= upper('x')) & (
        src['z'] >= lower('z')) & (src['z'] <= upper('z'))
    g = {k: v[keep] for k, v in src.items()}
    dx = g['x'] - frames['x'][:, None]
    dz = g['z'] - frames['z'][:, None]
    d2 = dx*dx + dz*dz
    t, i = np.nonzero((d2 >= g['lo']) & (d2 <= g['hi']))
    yaw = np.deg2rad(frames['yaw'].astype('f8'))[t]
    pitch = np.deg2rad(frames['pitch'].astype('f8'))[t]
    x, z = dx[t, i], dz[t, i]
    dy = g['y'][i] - frames['y'][t]
    forward = x*np.cos(yaw) + z*np.sin(yaw)
    side = np.abs(z*np.cos(yaw) - x*np.sin(yaw))
    w = forward*np.cos(pitch) - dy*np.sin(pitch)
    up = forward*np.sin(pitch) + dy*np.cos(pitch)
    test = (w > 1.45) & (F*(side-g['right'][i]) <= 226*w)
    test &= F*(up*w + forward*g['top'][i]) >= -226*w*w
    test &= F*(up*w + forward*g['base'][i]) <= 226*w*w
    t, i, w = t[test], i[test], w[test]
    resident = (frames['slots'][t] == g['key'][i, None]).any(axis=1)
    t, i, w = t[resident], i[resident], w[resident]
    delta = F*g['widthGain'][i]/w
    totals = np.bincount(t, minlength=size)
    return totals, g, t, i, delta, np.sqrt(d2[t, i]), w


def score(left, right, a, b):
    # Compare one interval to the extreme stem axes, not to the total ink
    # inside it. The gap between any two stems need not contain foliage.
    span = right - left
    def check(r):
        part = np.maximum(0., np.minimum(right, r) - np.maximum(left, -r))
        return 2*r, abs(2*r-span), part / (span + 2*r - part)
    return np.stack((span, *check(a), *check(b)), axis=-1).reshape(-1, 7)


def directions(src):
    chosen = np.flatnonzero(src['category'] == 1)
    ux = src['ax'][chosen] - src['x'][chosen, None]
    uz = src['az'][chosen] - src['z'][chosen, None]
    data = []
    for angle in np.arange(0, 180, 15):
        yaw = np.deg2rad(angle)
        pos = np.cos(yaw)*uz - np.sin(yaw)*ux
        data.append(score(pos.min(axis=1), pos.max(axis=1), src['shapeA'][chosen], src['shapeB'][chosen]))
    return describe(np.vstack(data))


def actual(frames, t, i, g, w):
    f = frames[t]
    yaw = np.deg2rad(f['yaw'].astype('f8'))
    pitch = np.deg2rad(f['pitch'].astype('f8'))
    def horizontal(x, y, z):
        x, y, z = (v-f[k][:, None] for v, k in zip([x, y, z], 'xyz'))
        side = z*np.cos(yaw[:, None]) - x*np.sin(yaw[:, None])
        forward = x*np.cos(yaw[:, None]) + z*np.sin(yaw[:, None])
        depth = forward*np.cos(pitch[:, None]) - y*np.sin(pitch[:, None])
        assert (depth > 0).all()
        return F*side/depth
    centre = horizontal(*(g[q][i, None] for q in 'xyz'))
    axes = horizontal(*(g['a'+q][i] for q in 'xyz'))
    shift = axes - centre
    return score(shift.min(axis=1), shift.max(axis=1), g['shapeA'][i]*F/w, g['shapeB'][i]*F/w)


def describe(stats):
    def item(values):
        return dict(median=float(np.median(values)), mean=float(np.mean(values)))
    names = ['span', 'widthA', 'errorA', 'overlapA', 'widthB', 'errorB', 'overlapB']
    return dict(samples=len(stats), closerA=int((stats[:, 2] < stats[:, 5]).sum()),
                higherA=int((stats[:, 3] > stats[:, 6]).sum()),
                **{k: item(v) for k, v in zip(names, stats.T)})


def run(root):
    src = subset()
    all_counts = []
    width_tests = []
    results = {}
    groups = ['tree1', 'tree9', 'rock1', 'rock9']
    values = {k: [] for k in groups}
    peaks = {}
    assert src['hi'].max() < 2700**2
    for p in sorted(Path(root).glob('*/*.poses')):
        frames = np.fromfile(p, POSE)
        for start in range(0, len(frames), 600):
            chunk = frames[start:start+600]
            counts, g, t, i, delta, d, w = replay(src, chunk)
            all_counts.append(counts)
            for k, key in enumerate(groups):
                valid = np.flatnonzero(g['category'][i] == k)
                if len(valid) == 0:
                    continue
                if key == 'tree9':
                    width_tests.append(actual(chunk, t[valid], i[valid], g, w[valid]))
                here = delta[valid]
                values[key].append(here)
                m = valid[here.argmax()]
                if key not in peaks or delta[m] > peaks[key]['width']:
                    peaks[key] = dict(arm=p.parent.name, label=p.stem, k=int(chunk['step'][t[m]]),
                                      i=int(g['i'][i[m]]), j=int(g['j'][i[m]]),
                                      range=float(d[m]), width=float(delta[m]))
    counts = np.concatenate(all_counts)
    for k in groups:
        if not values[k]:
            results[k] = dict(n=0)
            continue
        v = np.concatenate(values[k])
        results[k] = dict(n=len(v), median=float(np.median(v)), p95=float(np.percentile(v, 95)),
                          over10=int((v > 10).sum()), peak=peaks[k])
    assert counts.sum() == sum(q['n'] for q in results.values())
    return dict(views=len(counts), affected=int((counts > 0).sum()), maximum=int(counts.max()),
                candidates=int(counts.sum()), wider=results, directions=directions(src),
                projected=describe(np.vstack(width_tests)))


if __name__ == '__main__':
    data = run(RESULTS / 'missing18')
    print(data)
    save(RESULTS / 'tables18/standFit.json', data)
