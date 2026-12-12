"""Separate full-scene and terrain costs on the intersection of seven arms.

The short optical controls reuse the existing game code and data. A pair
of extra builds equalises __FILE__ string lengths. Verify the complete
ELFs before comparing lighting modes. No patch is written to a binary.
"""
from pathlib import Path
import hashlib
import shutil
import sys
import struct
import numpy as np
from build17 import HERE, WORK, RESULTS, build, metadata, sha, save, read_json
from seal17 import signature
from release17 import parameters
from matrix17 import SPLIT, run17, ready
from cost17 import aggregate, check_one, sc, series, route, read
from aligned17 import origin


EXTRA = {'lcl17': ('local17', 'local'), 'lit17': ('light17', 'candidate')}
EQUAL = ['raw17', 'lcl17', 'sun17', 'lit17']
LABELS = [s + '_10_1_' + p for s in SPLIT for p in ('0','3')]
OUT = RESULTS / 'tables'


def digest(b):
    return hashlib.sha256(b).hexdigest()


def code(elf):
    assert elf[:6] == b'\x7fELF\x01\x01'
    offset = struct.unpack_from('<I', elf, 32)[0]
    size, count, names = struct.unpack_from('<HHH', elf, 46)
    assert size == 40
    table = [struct.unpack_from('<10I', elf, offset + i*size) for i in range(count)]
    for rec in table:
        start = table[names][4] + rec[0]
        if elf[start:start+6] == b'.text\x00':
            return elf[rec[4]:rec[4]+rec[5]]
    raise ValueError('missing ELF text')


def record(prior):
    manifest = read_json(HERE / 'results/release.json')
    assert manifest == read_json(prior / 'results/regenerated17.json')
    ref = manifest['programs']
    canonical = None
    instructions = None
    summary = {}
    for arm in EQUAL:
        p = WORK if arm in EXTRA else prior
        name = EXTRA[arm][0] if arm in EXTRA else arm
        b = read_json(p / 'results' / arm / 'build.json')
        source = p / 'build' / arm / 'src'
        files = {f:sha(source / f) for f in b['source']}
        assert b['source'] == files
        assert signature(files) == ref[name]['source'] == ref['light17']['source']
        assert b['input'] == ref[name]['input'] == ref['light17']['input']
        elf = (p / 'builds' / arm / 'H6.elf').read_bytes()
        paint = (source.parent / 'material.bin').read_bytes()
        assert len(paint) == 153153 and elf.count(paint) == 1
        assert digest(paint) == b['material17'] == ref[name]['texture']
        assert digest(elf) == b['elf']
        if arm not in EXTRA:
            assert digest(elf) == ref[arm]['elf']['sha256']
        suffix = ('\\' + arm + '\\src').encode()
        assert elf.count(suffix) and len(arm) == 5
        neutral = elf.replace(paint, bytes(len(paint))).replace(suffix, b'\\input\\src')
        if canonical is None:
            canonical = neutral
            instructions = code(elf)
            palette = paint
        assert code(elf) == instructions and neutral == canonical
        # The detail atlas, mip chain and actor field must be identical.
        assert paint[20737:] == palette[20737:]
        summary[arm] = dict(elf=digest(elf), palette=digest(paint), bytes=len(elf),
                            paths=elf.count(suffix), materialOffset=elf.index(paint),
                            mode=b['bake17'], changes=sum(a!=b for a,b in zip(paint,palette)))
    return dict(arms=summary, code=digest(instructions), codeBytes=len(instructions),
                normalized=digest(canonical), source=ref['light17']['source'])


def prepare(prior):
    metadata()
    manifest = read_json(HERE / 'results/release.json')
    for arm, (parent, image) in EXTRA.items():
        for ext in ('.iso', '.json'):
            f = image + ext
            if not (WORK / f).exists():
                shutil.copyfile(prior / f, WORK / f)
        assert sha(WORK / (image + '.iso')) == manifest['discs'][image]['sha256']
        if not (WORK / 'builds' / arm / 'build.json').is_file():
            args = list(parameters(parent))
            args[0] = arm
            build(*args)
    checks = record(prior)
    save(OUT / 'factor17-code.json', checks)
    print('Identical code', checks['codeBytes'], checks['code'], flush=True)


def acquire(prior):
    assert record(prior) == read_json(OUT / 'factor17-code.json')
    for i, label in enumerate(LABELS):
        for arm in list(EXTRA)[::1 if i%2 == 0 else -1]:
            if (WORK / 'hold17').exists():
                raise SystemExit('Paused before ' + arm + ' ' + label)
            if not ready(arm, label):
                run17.job(EXTRA[arm][1], arm, label)
            assert ready(arm, label)


def data(prior, label):
    base, full = ('CX','X17') if route(label) in ('walkway','dense','soar') else ('C16','C17')
    names = [base, full, 'flat17', *EQUAL]
    arrays = {}
    meta = {}
    for arm in names:
        root = (WORK if arm in EXTRA else prior) / 'results'
        steps = root / 'tables/steps' / arm
        if arm in EXTRA:
            check_one(arm, label)
        job = read_json(root / arm / label / 'run.json')
        info = read_json(steps / (label + '.json'))
        assert info['trace'] == sha(root / arm / label / 'H6.bin.gz')
        for k in ('application','profile','firmware','config'):
            if not meta:
                continue
            assert meta[base][k] == info[k], (label, arm, k)
        assert job['elf'] == info['elf'] and job['disc'] == info['disc']
        with np.load(steps / (label + '.npz'), allow_pickle=False) as archive:
            arrays[arm] = (archive['data'], archive['keys'])
        meta[arm] = info
    return dict(zip(('C16b','C17','flat17',*EQUAL),arrays.values()))


def common(trials, shifted):
    starts = {a:origin(x) if shifted else 0 for a,(x,keys) in trials.items()}
    assert None not in starts.values()
    n = min(len(x)-starts[a] for a,(x,keys) in trials.items())
    mask = np.ones(n, dtype=bool)
    anchor = None
    out = {}
    for arm, (values, fingerprints) in trials.items():
        sl = slice(starts[arm],starts[arm]+n)
        rows, keys = values[sl], fingerprints[sl]
        if anchor is None:
            anchor = keys
        mask &= (rows[:,2] == 1) & (keys[:,2] != np.void(bytes(16))) & (anchor == keys).all(axis=1)
        out[arm] = rows
    return {a:x[mask] for a,x in out.items()}, starts


def brief(rows):
    if not len(rows):
        return dict(n=0)
    r = aggregate(rows)
    names = 'n mean p95 p99 peak late lost over10 pressure reads readBytes overAlignment2 alignMean packMean bakeMean sendMean uvMean triMean'
    return {k:r[k] for k in names.split()}


def contrast(x,y):
    if not len(x):
        return dict(n=0)
    delta = (y-x)[:,sc('service')]
    return dict(n=len(x), mean=float(delta.mean()), median=float(np.median(delta)),
                p05=float(np.percentile(delta,5)), p95=float(np.percentile(delta,95)),
                p99=float(np.percentile(delta,99)), peak=float(delta.max()),
                earlier=int((delta<0).sum()), later=int((delta>0).sum()),
                waits=int((np.maximum(x[:,sc('align')],y[:,sc('align')])>2).sum()))


PAIRS = [('C16b','C17'), ('flat17','lit17'), ('raw17','lcl17'), ('lcl17','sun17'),
         ('sun17','lit17'), ('raw17','lit17'), ('lit17','C17')]


def stress(trials, observations):
    """Report a separate bounded comparison on forced budget changes.

    Use the largest pairwise spread across the entire set of programs.
    Keep the two original exact populations untouched. No service-time
    value participates in eligibility.
    """
    assert trials.keys() == observations.keys()
    n = min(len(x) for x, _ in trials.values())
    first = next(iter(trials))
    _, anchor = trials[first]
    shown = np.ones(n, dtype=bool)
    common_cut = anchor[:n,2] != np.void(bytes(16))
    exact = common_cut.copy()
    for arm, (x, keys) in trials.items():
        assert len(observations[arm]) == len(x)
        assert np.array_equal(x[:n,sc('k')], np.arange(n))
        shown &= (x[:n,2] == 1)
        same = keys[:n] == anchor[:n]
        common_cut &= same[:,2:].all(axis=1)
        exact &= same.all(axis=1)
    accepted = []
    error = []
    limits = ('metres', 'degrees', 'phase', 'deltaSeconds')
    for k in np.flatnonzero(shown & common_cut):
        records = [r[k] for r in observations.values()]
        assert all(r['k'] == k for r in records)
        if any(len({r[c] for r in records}) != 1
               for c in ('clip','sample','actors','legs','vx','vz','cap')):
            continue
        def spread(*cols):
            return max(max(r[c] for r in records) - min(r[c] for r in records) for c in cols)
        bounds = (spread('x','z','eye','h','px','pz','actorY'),
                  spread('yaw','pitch','heading'), spread('phase'), spread('dt'))
        if max(bounds[:3]) <= 0.001:
            accepted.append(int(k))
            error.append(bounds)
    result = dict(visible=int(shown.sum()), commonCut=int((shown & common_cut).sum()),
                  exact=int((shown & exact).sum()), bounded=len(accepted),
                  maxSpread={s:max((float(e[i]) for e in error), default=None) for i,s in enumerate(limits)},
                  steps=accepted, caps={})
    for cap in (4500, 3000, 7168):
        which = [k for k in accepted if observations[first][k]['cap'] == cap]
        values = {a:x[which] for a,(x,_) in trials.items()}
        result['caps'][str(cap)] = dict(arms={a:brief(x) for a,x in values.items()},
            effects={a+'-'+b:contrast(values[a],values[b]) for a,b in PAIRS if a in values and b in values})
    assert sum(group['arms'][first]['n'] for group in result['caps'].values()) == len(accepted)
    return result


def forced(prior, label, trials):
    assert label.startswith('pressure_')
    observations = {}
    for arm in trials:
        root = WORK if arm in EXTRA else prior
        name = 'C16' if arm == 'C16b' else arm
        observations[arm] = read(root / 'results' / name / label)[2]
    return stress(trials, observations)


def measure(prior):
    assert record(prior) == read_json(OUT / 'factor17-code.json')
    sets = {label:data(prior,label) for label in LABELS}
    summary = {}
    details = []
    differences = []
    for mode in ('visible','sameStep','movement'):
        for scene in ('0','3'):
            batch = {}
            for label, inputs in sets.items():
                if not label.endswith('_' + scene):
                    continue
                chosen = {a:v[v[:,1]==2] for a,(v,_) in inputs.items()}
                start = dict.fromkeys(inputs,0)
                if mode != 'visible':
                    chosen, start = common(inputs, mode=='movement')
                    for a,b in PAIRS:
                        differences.append(dict(label=label, mode=mode, start=a, end=b,
                                                **contrast(chosen[a],chosen[b])))
                for arm, x in chosen.items():
                    batch.setdefault(arm,[]).append(x)
                    details.append(dict(label=label, mode=mode, arm=arm, origin=start[arm], **brief(x)))
            values = {a:np.concatenate(seq) for a,seq in batch.items()}
            key = mode + '-' + scene
            r = dict(arms={a:brief(x) for a,x in values.items()})
            if mode != 'visible':
                r['effects'] = {a+'-'+b:contrast(values[a],values[b]) for a,b in PAIRS}
                assert len({len(v) for v in values.values()}) == 1
            summary[key] = r
            print(key, {a:(len(v),round(brief(v).get('mean',0),4)) for a,v in values.items()})
    for scene in ('0','3'):
        label = 'pressure_10_1_' + scene
        summary['stress-' + scene] = forced(prior, label, sets[label])
    save(OUT / 'factor17.json', summary)
    series(OUT / 'factor17.csv', details)
    series(OUT / 'factor17-effects.csv', differences)


if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve()
    assert root != WORK.resolve() and WORK.name == 'focus17'
    for stage in sys.argv[2:] or ['prepare','acquire','measure']:
        {'prepare':prepare, 'acquire':acquire, 'measure':measure}[stage](root)
