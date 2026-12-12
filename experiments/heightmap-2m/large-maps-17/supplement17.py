"""Independent confirmation, corner films and selected brightness changes.

Run in the main environment with paths to the separate optical and repeat
work directories. Never fold these samples into the main distributions.
"""
from pathlib import Path
import csv
import json
import sys

from qualification17 import boot, columns, coarse, read_json, save, sha, OUT, HERE, WORK, RESULTS
from focus17 import ARMS, CASES, label, executable
from events17 import predicate
from recheck17 import schedule
from factor17 import EXTRA, LABELS

REFERENCE = 'C17/speed20-q1_10_1_3'


def authenticate(work, jobs, programs):
    anchor = read_json(RESULTS / REFERENCE / 'run.json')
    manifest = read_json(HERE / 'results/release.json')
    paused = []
    checked = {}
    for arm, name, disc in jobs:
        path = work / 'results' / arm / name
        job = read_json(path / 'run.json')
        for key in ('profile', 'application', 'bios', 'speed', 'cpu', 'gs'):
            assert job[key] == anchor[key], (arm, name, key)
        assert job['hostfs'] and not job['pine'] and '-elf' in job['flags']
        expected = manifest['base']['disc'] if disc == 'base' else manifest['discs'][disc]
        assert job['disc'] == expected['sha256']
        assert job['elf'] == programs[arm] == read_json(path.parent / 'build.json')['elf']
        log = (work / 'runs' / arm / name / 'emulog.txt').read_text(errors='replace')
        if '(VMManager) Pausing...' in log:
            paused.append(arm + '/' + name)
        checked[arm + '/' + name] = sha(path / 'H6.bin.gz')
    assert len(checked) == len(jobs)
    return dict(count=len(checked), pauses=paused, traces=checked)


def verify_captures(work):
    rows = work / 'results/tables'
    shots = work / 'media17'
    manifest = read_json(HERE / 'results/release.json')
    site = read_json(rows / 'events17-sites.json')
    tasks = site['tasks']
    windows = read_json(rows / 'events17-source.json')
    assert windows['gate'] == predicate(tasks)
    programs = read_json(rows / 'focus-source.json') | windows['checks']
    assert len(programs) == 6
    for arm, item in programs.items():
        native = manifest['programs'][item['original']]
        assert item['arm'] == arm and item['restoredSource'] == native['source']
        assert item['texture'] == native['texture']
    jobs = [(executable(case, side), label(case), d) for case in CASES for _, side, d in ARMS]
    jobs += [('E' + side, name, d) for name in sorted(tasks) for _, side, d in ARMS]
    ids = {n:r['elf'] for n,r in programs.items()}
    checks = authenticate(work, jobs, ids)

    cases = {}
    for case in CASES:
        info = read_json(rows / (case + '-final.json'))
        assert info['name'] == case
        assert sha(shots / info['path']) == info['movie']['sha256']
        assert info['end'] - info['start'] + 1 == int(info['movie']['nb_read_frames'])
        cases[case] = columns(info, 'groundOnly matched alsoTimed shift refOffset start end seconds')
        cases[case]['targets'] = [{k:v for k,v in target.items() if k != 'photos'}
                                  for target in info['targets']]
    report = read_json(rows / 'events17.json')
    pictures = read_json(rows / 'events17-frames.json')
    with (rows / 'events17.csv').open(encoding='utf-8', newline='') as f:
        samples = list(csv.DictReader(f))
    assert len(samples) == report['total'] == site['samples']
    assert site['samples'] == read_json(OUT / 'motion17.json')['nominal']['all']['over8']
    assert pictures['distinct'] == report['unique']
    assert len(pictures['records']) == report['counts'].get('paired', 0)
    files = set()
    for rec in pictures['records']:
        for side in ('C16b', 'C17'):
            a,b = rec['frames'][side]
            assert a['step'] + 1 == b['step']
            for snap in (a,b):
                name = snap['file']['name']
                assert sha(shots / name) == snap['file']['sha256']
                files.add(name)
    assert len(files) == pictures['files']
    return dict(jobs=checks, programs=ids, corners=cases, events=report, frames=len(files))


def verify_effects(work):
    rows = work / 'results/tables'
    evidence = read_json(rows / 'factor17-code.json')
    programs = {a:v['elf'] for a,v in evidence['arms'].items() if a in EXTRA}
    anchor = read_json(HERE / 'results/release.json')
    assert evidence['source'] == anchor['programs']['light17']['source']
    for arm in ('raw17', 'sun17'):
        assert evidence['arms'][arm]['elf'] == anchor['programs'][arm]['elf']['sha256']
    jobs = [(arm, label, disc) for arm, (_, disc) in EXTRA.items() for label in LABELS]
    checks = authenticate(work, jobs, programs)
    assert checks['count'] == 24
    return dict(jobs=checks, identity=evidence, populations=read_json(rows / 'factor17.json'))


def verify_repeat(work):
    m = read_json(HERE / 'results/release.json')
    for f in ('seal17.json', 'host-tools17.json', 'regenerated17.json'):
        assert read_json(work / 'results' / f) == read_json(RESULTS / f)
    proof = read_json(work / 'results/tables/confirmation.json')
    timed = [(arm, name, 'base' if arm in m['base'] else 'candidate') for arm, name in schedule()]
    ids = {arm:(m['base'][arm] if d == 'base' else m['programs'][arm]['elf'])['sha256']
           for arm, _, d in timed}
    checks = authenticate(work, timed, ids)
    assert checks['count'] == proof['jobs'] == 36
    for key, trace in checks['traces'].items():
        item = proof['receipts'][key]
        assert trace == item['trace'] and item['firstTrace'] == sha(RESULTS / key / 'H6.bin.gz')
    play = boot(work, 'play17')
    tour = read_json(work / 'results/tour17/summary.json')
    assert not (tour['hostfs'] or tour['override'])
    assert tour['disc'] == play['disc'] == m['discs']['candidate']['sha256']
    assert tour['elf'] == play['elf'] == m['programs']['play17']['elf']['sha256']
    assert proof['pacing'] == tour['pacing'] and tour['pacing']['hostLimited']
    return dict(boot=play, walk=tour, jobs=proof['jobs'], paused=checks['pauses'],
                visible={k:v['visible'] for k,v in proof['receipts'].items()},
                matched=proof['matched'], overlaps=proof['overlappingEvents'])


def receipt(extra, second):
    assert len({extra, second, WORK.resolve()}) == 3
    report = coarse(dict(scope='Additional PCSX2 runs. Excluded from the primary populations.',
                    disc=read_json(RESULTS / 'seal17.json')['primary'],
                    captures=verify_captures(extra), effects=verify_effects(extra), confirmation=verify_repeat(second)))
    text = json.dumps(report, ensure_ascii=True, allow_nan=False)
    assert not any(token in text.lower() for token in ('bios', 'users/', 'users\\', ':\\', ':/'))
    save(OUT / 'supplement17.json', report)
    print('Supplement', len(text), 'bytes', sha(OUT / 'supplement17.json'))


if __name__ == '__main__':
    receipt(*(Path(arg).resolve() for arg in sys.argv[1:]))
