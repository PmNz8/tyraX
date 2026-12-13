"""Check published measurements. Only --iso and --capture need local game data.

This checks the supplied records against each other. Repeating the measurement
or proving an executable was run requires the separate raw evidence.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
RESULTS = HERE / 'results'
PARENT = HERE.parent / 'large-maps-17' / 'results'
COUNTS = 'n late lost over10 pressure blocked denied reads readBytes installs evicts'.split()
EDITIONS = ('C17c', 'H18')


def read(name, folder=RESULTS):
    return json.loads((folder / f'{name}.json').read_text(encoding='utf-8'))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stamp(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def disc_layout(product):
    disc = product['dvd']
    require(not disc['bytes'] % 2048, 'unaligned disc')
    end = 0
    for name, file in sorted(disc['files'].items(), key=lambda item: item[1]['lba']):
        start = 2048 * file['lba']
        end_at = start + file['bytes']
        require(end <= start < end_at <= disc['bytes'], f'invalid extent for {name}')
        end = end_at
    for key, artifact in [('PAGES.BIN', product['world']['pages64.bin']),
                          ('TYRAX.ELF', product['programs']['play18']['elf'])]:
        require(all(disc['files'][key][k] == artifact[k] for k in ('bytes', 'sha256')), key)


def check_image(path, disc):
    """Read the whole image once. Also check the recorded extents of the data files."""
    require(path.is_file() and path.stat().st_size == disc['bytes'], 'wrong image length')
    whole = hashlib.sha256()
    ranges = [(2048 * f['lba'], 2048 * f['lba'] + f['bytes'], name, hashlib.sha256())
              for name, f in disc['files'].items()]
    offset = 0
    with path.open('rb') as fp:
        while block := fp.read(1 << 20):
            whole.update(block)
            for start, stop, _, digest in ranges:
                lo, hi = max(start, offset), min(stop, offset + len(block))
                if lo < hi:
                    digest.update(memoryview(block)[lo - offset:hi - offset])
            offset += len(block)
    for _, _, name, digest in ranges:
        require(digest.hexdigest() == disc['files'][name]['sha256'], f'file mismatch in {name}')
    require(offset == disc['bytes'] and whole.hexdigest() == disc['sha256'], 'disc mismatch')
    print(f"DVD verified, {len(ranges)} extents, SHA-256 {disc['sha256']}")


def verify_rows(rows, runs, discs, timing):
    pairs = {}
    seen = set()
    for r in rows:
        key = (r['group'], r['test'], r['parts'])
        side = r['edition']
        pair = pairs.setdefault(key, set())
        require(side in EDITIONS and side not in pair and r['parts'] in ('0', '3'),
                f'unexpected or duplicate side of {key}')
        pair.add(side)
        require(re.fullmatch('[a-f0-9]{64}', r['trace']) and r['trace'] not in seen,
                f'duplicate or invalid trace in {key}')
        seen.add(r['trace'])
        require(r['disc'] == discs[side]['sha256'], f'wrong disc in {key}')
        require(r['elf'] == runs[r['arm']]['elf']['sha256'], f'wrong executable in {key}')
        require(int(r['n']) > 0 and all(int(r[k]) >= 0 for k in COUNTS), f'invalid count in {key}')
        require(0 <= float(r['p95']) <= float(r['p99']) <= float(r['peak']), f'quantiles in {key}')
        # A request covers one page of nine or seventeen sectors.
        extra, remainder = divmod(int(r['readBytes']) - int(r['reads']) * 9 * 2048, 8 * 2048)
        require(not remainder and 0 <= extra <= int(r['reads']), f'page sizes in {key}')
        require(not extra or side == 'H18', f'extended page in control {key}')
    require(len(pairs) == timing['pairs'] and all(len(p) == 2 for p in pairs.values()),
            'incomplete comparison')
    print(f"Paired runs {len(pairs)}, distinct trace identifiers {len(seen)}")
    for group, part in [('full', '3'), ('terrain', '0')]:
        for side in EDITIONS:
            stats = timing['visible'][group][side]
            subset = [r for r in rows if r['parts'] == part and r['edition'] == side]
            for k in COUNTS:
                require(sum(int(r[k]) for r in subset) == stats[k], f'{side} {group} {k}')
            require(max(float(r['peak']) for r in subset) == stats['peak'], f'{side} {group} peak')
            avg = math.fsum(int(r['n']) * float(r['mean']) for r in subset) / stats['n']
            require(math.isclose(avg, stats['mean'], rel_tol=0, abs_tol=1.e-9), f'{side} {group} mean')
            print(f"{side:4} {group:7} {stats['n']:6} frames, {avg:.3f} ms mean, "
                  f"{stats['peak']:.3f} ms max, {stats['late']} late, {stats['lost']} lost")


def coverage(product):
    stands = read('stands18')
    counts = read('thresholds18')
    require(stands['e2'] == product['world']['sites.bin']['sha256'], 'site digest')
    with (RESULTS / 'siteLevels.csv').open(encoding='utf-8', newline='') as fp:
        details = list(csv.DictReader(fp))
    models = {int(r['model']): r for r in details if r['level'] == '0'}
    require(len(details) == 66 and set(models) == set(range(1, 23)), 'site models')
    for threshold in range(3):
        part = [r for r in details if int(r['level']) == threshold]
        require(len(part) == len({r['model'] for r in part}) == 22, 'threshold coverage')
        for r in part:
            model = models[int(r['model'])]
            require(all(r[k] == model[k] for k in ('group', 'n')), 'inconsistent site classes')
        for group, q in counts.items():
            n = sum(int(r['n']) for r in part if r['group'] == group)
            require(n == q['entries'], f'plot population for {group}')
    # Ledges share the outcrop LOD rule but only spires and cliffs form far rock groups.
    rocks = sum(int(models[i]['n']) for i in (19, 20))
    for level in ('4', '5', '6'):
        block = stands[level]
        require(block['span'] ** 2 * block['blocks'] == 32768 ** 2, f'coverage at {level}')
        require(block['trees'] == counts['tree']['entries'], f'trees at {level}')
        require(block['rocks'] == rocks, f'rocks at {level}')
        require(block['treeGroups'] + block['rockGroups'] == block['occupied'], f'groups at {level}')
    decisions = read('checkedLevels')
    for key, column in [('submissions', 'n'), ('differing', 'differing'), ('marginal', 'marginal')]:
        require(sum(t[column] for t in decisions['observed']) == decisions[key], f'LOD {key}')
    print(f"Occupied plots {sum(p['entries'] for p in counts.values())}, "
          f"sampled submissions {decisions['submissions']}")


def playback(index, runs, discs):
    """Check receipt identities and bounds before using any capture hashes."""
    require((index['width'], index['height'], index['format'], index['step']) == (448, 448, 'RGBA8', 1),
            'wrong capture format')
    cases = {'oak40': (1090, [350, 351]), 'shale': (490, [335, 473])}
    arms = {'control18': 'C17c', 'woods18': 'H18'}
    pending = {(arm, route) for arm in arms for route in cases}
    for r in index['recordings']:
        arm, route = pair = r['arm'], r['route']
        require(pair in pending, 'duplicate or unexpected recording')
        pending.remove(pair)
        n, samples = cases[route]
        require((r['first'], r['n']) == (150, n), f'wrong window in {pair}')
        require(r['disc'] == discs[arms[arm]]['sha256'], f'wrong capture disc in {pair}')
        require(r['program'] == runs[arm]['elf']['sha256'], f'wrong capture program in {pair}')
        require(r['reference']['bytes'] == (150 + n) * 448 * 448 * 4, f'capture size in {pair}')
        require([e['k'] for e in r['examples']] == samples, f'wrong sample steps in {pair}')
        for k in ('view', 'rider', 'equalCut', 'equalOrder', 'rgba', 'rgb'):
            require(type(r[k]) is int and 0 <= r[k] <= n, f'invalid {k} in {pair}')
        require(r['rgba'] <= r['rgb'] and r['equalOrder'] <= r['equalCut'], f'inconsistent counts in {pair}')
        values = [r['reference']['sha256']]
        for entry in [r, *r['examples']]:
            values.extend((entry['original'], entry['recovery']))
        require(all(re.fullmatch('[a-f0-9]{64}', s) for s in values), f'bad frame digest in {pair}')
        hits = sum(e['original'] == e['recovery'] for e in r['examples'])
        require(hits <= r['rgba'] <= n - len(samples) + hits, f'inconsistent examples in {pair}')
        require((r['original'] == r['recovery']) == (r['rgba'] == n), f'inconsistent sequence in {pair}')
    require(not pending, 'incomplete recording set')
    print('Checked 4 recording pairs and 8 example pairs against their program and disc identities.')


def check_capture(path, index):
    """Read either a raw RGBA frame or a complete H6.gs file, without decoding video."""
    frame = index['width'] * index['height'] * 4
    size = path.stat().st_size
    rows = index['recordings']
    variants = ('original', 'recovery')
    matches = []
    if size == frame:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        for r in rows:
            for e in r['examples']:
                for key in variants:
                    if e[key] == digest:
                        matches.append(f"{r['arm']} {r['route']} step {e['k']} {key}")
    else:
        possible = [r for r in rows if r['reference']['bytes'] == size]
        require(possible, 'expected a raw 448 x 448 RGBA frame or a supported full recording')
        complete, sequence = hashlib.sha256(), hashlib.sha256()
        samples = {}
        # The file includes the lead-in. Only the sequence comparison excludes it.
        with path.open('rb') as f:
            for k in range(size // frame):
                pixels = f.read(frame)
                require(len(pixels) == frame, 'unexpected end of recording')
                complete.update(pixels)
                if k >= possible[0]['first']:
                    item = hashlib.sha256(pixels).digest()
                    sequence.update(item)
                    samples[k] = item.hex()
            require(not f.read(1), 'recording grew during verification')
        for r in possible:
            if complete.hexdigest() == r['reference']['sha256']:
                require(sequence.hexdigest() == r['original'], 'raw file and sequence receipts disagree')
                matches.append(f"{r['arm']} {r['route']} original including lead-in")
            for key in variants:
                if sequence.hexdigest() != r[key]:
                    continue
                require(all(samples[e['k']] == e[key] for e in r['examples']), 'recorded example mismatch')
                matches.append(f"{r['arm']} {r['route']} {key} after lead-in")
    require(matches, 'no match among the recorded examples or sequences')
    for s in matches:
        print('Matched', s)


def run(iso=None, capture=None):
    product = read('products18')
    disc_layout(product)
    discs = dict(C17c=read('playq17', PARENT)['disc'], H18=product['dvd'])
    runs = {**read('release', PARENT)['programs'], **product['programs'], **read('canopy18')['arms']}
    record = read('qualification18')
    raw = (RESULTS / 'optical18.csv').read_bytes()
    require(stamp(raw) == record['timing']['routeTable'], 'route table checksum')
    rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8'))))
    verify_rows(rows, runs, discs, record['timing'])
    mem = record['memory']
    require(mem['ee'] + mem['eeRemaining'] == mem['net'] == 20 << 20, 'EE total')
    require(mem['reserve'] == 8 << 20, 'reserve')
    require(mem['volume'] == discs['H18']['bytes'] == discs['C17c']['bytes'] + mem['volumeGrowth'],
            'disc growth')
    require(mem['gs'] + mem['gsRemaining'] == 4 << 20, 'GS total')
    for side in EDITIONS:
        usage = max(float(r['bytesGSMax']) for r in rows if r['edition'] == side)
        require(usage == mem['gs'] - (mem['gsGrowth'] if side == 'C17c' else 0), f'GS in {side}')
    coverage(product)
    evidence = read('playback18')
    playback(evidence, runs, discs)
    if capture is not None:
        check_capture(capture, evidence)
    if iso is not None:
        check_image(iso, product['dvd'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iso', type=Path, help='also read a local copy of the Rush game disc')
    parser.add_argument('--capture', type=Path, help='match a raw RGBA example or a full H6.gs recording')
    args = parser.parse_args()
    run(args.iso, args.capture)
