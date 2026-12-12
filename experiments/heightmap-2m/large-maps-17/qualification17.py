"""Condense the private evidence into a path-free public measurement receipt.

Run after the matrix and all observers. No private captures, firmware, native
profiles, geometry or local paths go into the receipt. Each population is
defined by its original labels. See the accompanying tables for exclusions.
"""
from collections import Counter
import csv
import gzip
import json
import re
import numpy as np
from bake17 import BASE, HERE, BAKE, sha
from cost17 import GAME, MAIN, OUT, MS, at
from matrix17 import GROUPS, ORACLE, PROOF, RESULTS, WORK, medium, plan, ready, read_json, save
from reappearance17 import ISOLATED, REPHOTO, SETTLEMENT

SIDES = ('C16b', 'C17')
SCOPE = 'PCSX2, nominal guest clocks. No physical PS2 measurements.'


def columns(rec, names):
    return {k: rec[k] for k in names.split()}


def table(name):
    with (OUT/(name+'.csv')).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def coarse(value):
    if isinstance(value, dict):
        return {k: coarse(v) for k, v in value.items()}
    if isinstance(value, list):
        return [coarse(v) for v in value]
    if isinstance(value, float):
        return round(value, 7)
    return value


def validate_jobs():
    jobs = plan([*GROUPS, 'flyby'])
    assert [list(t) for t in jobs] == read_json(RESULTS/'matrix17.json')
    discs = read_json(HERE/'results/release.json')
    receipts = read_json(RESULTS/'regenerated17.json')
    assert receipts == discs
    shared = set()
    pauses = []
    supplemental = [('return-ground',a,ISOLATED) for a in ('returnC','trace17')]
    supplemental += [('return-photos',a,REPHOTO) for a in ('C16','C17')]
    supplemental += [('return-settlement',a,SETTLEMENT) for a in ('C16','C17')]
    for group, arm, label in jobs + supplemental:
        assert ready(arm, label), (group, arm, label)
        job = read_json(RESULTS/arm/label/'run.json')
        b = read_json(RESULTS/arm/'build.json')
        assert b['elf'] == job['elf']
        record = discs['programs'].get(arm)
        if record:
            assert job['elf'] == record['elf']['sha256']
        else:
            assert job['elf'] == discs['base'][arm]['sha256']
        m = medium(arm)
        target = discs['base']['disc'] if m == 'base' else discs['discs'][m]
        assert job['disc'] == target['sha256'], (group, arm, label)
        assert job['hostfs'] and '-elf' in job['flags'] and not job['pine']
        assert job['speed']['EECycleRate'] == job['speed']['EECycleSkip'] == '0'
        assert job['speed']['fastCDVD'] == 'false'
        shared.add(tuple(job[k] for k in ('application','profile','bios')))
        log = (WORK/'runs'/arm/label/'emulog.txt').read_text(errors='replace')
        if '(VMManager) Pausing...' in log:
            pauses.append(arm+'/'+label)
    assert len(shared)==1, len(shared)
    app, profile, _ = shared.pop()
    return dict(jobs=len(jobs), groups=dict(Counter(g for g,a,l in jobs)),
                extraFrames=[a+'/'+l for _,a,l in supplemental],
                pcsx2=app, profile=profile, speed=job['speed'],
                gs=columns(job['gs'],'Renderer upscale_multiplier'),
                paused=pauses, interrupted=sum(1 for _ in (WORK/'interrupted').glob('*/emulog.txt')),
                matrix=sha(RESULTS/'matrix17.json'))


def boot(folder, arm):
    receipts = folder/'results'
    record = read_json(receipts/'standalone16.json')
    assert not record['hostfs'] and not record['override']
    release = read_json(WORK/'results/regenerated17.json')
    assert arm in ('minC', 'play17')
    build = (release['base'][arm] if arm == 'minC' else release['programs'][arm]['elf'])
    image = (release['base']['disc'] if arm == 'minC' else release['discs']['candidate'])
    assert record['disc'] == image['sha256'] == read_json(folder/'candidate.json')['sha256']
    assert record['elf'] == build['sha256'] == sha(folder/'builds'/arm/'H6.elf')
    reference = read_json(RESULTS/'C17/south-40-q1_10_1_3/run.json')
    assert record['profile'] == reference['profile'] and record['pcsx2'] == reference['application']
    assert record['bios'] == reference['bios']
    from confirm16 import standalone
    assert record == standalone(receipts, arm)
    # The upstream summary exports fastSamples only for its literal minC arm.
    controller = read_json(receipts/'controller16.json')
    moving = (s for s in controller['samples'] if s['ok'] and not s['panel'] and s['moved'] > 0)
    fast = sum(s['fast'] != 0 for s in moving)
    assert record.setdefault('fastSamples', fast) == fast
    assert record['pagePeak'] == 51 and record['busyPages'] > 10
    assert record['shots'] and record['walkSamples'] and record['flySamples'] and record['fastSamples']
    assert len(record['poses']) > 1 and len(record['clips']) > 1 and record['propPeak'] > 16
    entry = (receipts/arm/'disc/guest.txt').read_text(errors='replace')
    reveal = re.search(r'H9 reveal frame=(\d+) elapsed=(\d+)',entry)
    return dict(**columns(record,'disc elf steps busyPages pagePeak propPeak clips shots padSamples walkSamples flySamples fastSamples'),
                reveal=int(reveal[1]), fromMainMs=int(reveal[2])/MS,
                poses=len(record['poses']), stalls=len(record['stalls']))


def geography():
    p = read_json(OUT/'projection17.json')
    r = read_json(BAKE/'light-proof.json')
    regions = np.asarray([a['counts'] for a in p['regions4km']])
    assert np.array_equal(regions.sum(axis=0), p['cellClass'])
    assert r['vertices']==r['lit']+r['soft']+r['shadow']==16385**2
    assert p['triangles']==2*16384**2
    audit = {}
    for mode in ('full', 'albedo', 'local', 'sun'):
        decoded = read_json(BAKE/('audit-'+mode+'.json'))
        audit[mode] = columns(decoded,'locations checksumErrors colorErrors heightBitErrors kindErrors')
    clocks = {}
    for task in ('sun','paint-author','pack-full','flight'):
        cost = read_json(BAKE/(task+'.json'))
        clocks[task] = {k:cost[k] for k in ('elapsed','peakPrivate','peakResident') if k in cost}
    return dict(**columns(p,'classes cellClass stretch thresholds above lightByVertex'),
                regionsPerClass=(regions>0).sum(axis=0).tolist(),
                **columns(r,'vertices lit shadow soft clearWithNoSun blockedWithFullSun maxFullShadowMetres quantization'),
                rays=columns(r['sample'],'count maxLSB skyVsDense'), audits=audit, host=clocks)


def waits():
    summary = read_json(OUT/'impact17.json')
    rec = table('repeats17') if any(p['incidents'] for p in summary['repeats']) else []
    repeated = {}
    for arm in sorted({p['arm'] for p in summary['repeats']}):
        subset = [r for r in rec if r['arm']==arm and (int(r['miss']) or float(r['service'])>GAME)]
        same = [r for r in subset if all(int(r[k]) for k in ('sameCamera','sameRider','sameGeometry','sameTowns'))]
        repeated[arm] = dict(lateOrMiss=len(subset), exactOther=len(same),
            nearOtherLateOrMiss=sum(float(r['maxNear'])>GAME or int(float(r['lostNear']))>0 for r in same))
    return dict(repeats=len(summary['repeats']),radius=summary['stepsAround'],events=repeated,
        visible={k:{s:columns(v['visible'],'n late lateWithWait lost lostWithWait incidents finishWaitDifference')
                for s,v in summary['populations'][k].items()} for k in ('main','terrain','terrainOther','northwest-0')})


def timing():
    records = read_json(OUT/'distributions.json')
    aligned = read_json(OUT/'aligned17.json')
    metrics = 'n mean p95 p99 peak late lost over10 pressure reads readBytes'
    names = ('main','moving','mainMatched','representative','representativeAll','terrain','regional',
             'speed20Matched-3','speed40Matched-3','denseMatched-3','speed20Matched-0','speed40Matched-0',
             'pressureTerrain','pressureFull','nw-40-0','nw-20-0','nw-40-3','nw-20-3')
    costs = {k:{s:columns(v,metrics) for s,v in records[k].items()} for k in names}
    control = {}
    for k in sorted(records):
        if k.startswith('control-'):
            control[k] = {s:columns(v,metrics) for s,v in records[k].items()}
    motion = {k:{s:columns(v,metrics) for s,v in rows.items()} for k,rows in aligned.items()
              if (k.startswith('exact-nw-') or k.startswith('bounded-forced-')) and k.endswith('-pressure')}
    assert len(table('paired'))==156
    assert len(read_json(OUT/'measurements.json'))==264
    thresholds = read_json(OUT/'threshold17.json')
    repeats = {k:{name:n for name,n in v.items() if name!='steps'} for k,v in thresholds['repeats'].items()}
    transitions = {k:columns(v,'baseline selectedCount newlyAbove nowWithin newlyAboveWithoutWait')
       for k,v in thresholds['pairs'].items() if v['newlyAbove']['n'] or v['nowWithin']['n']}
    return dict(absoluteAndPaired=costs, ablation=control, offsetPairs=motion, waits=waits(),
                matchedTerrain=transitions, repeatedTerrain=repeats)


def streams():
    streams = table('stream')
    handling = table('arrival')
    cost = read_json(OUT/'impact17.json')['populations']
    result = {}
    for side in SIDES:
        main = [r for r in streams if r['edition']==side and r['group'] in MAIN and r['parts']=='3']
        assert len(main)==52
        totals = {k:sum(int(r[k] or 0) for r in main) for k in
            ('issues','installs','bytesIssued','bytesInstalled','cancel','invalid','returns','payload')}
        assert totals['bytesIssued']==cost['main'][side]['all']['sectors']*2048
        travel = {r['route']:{k:int(r[k] or 0) for k in ('issues','installs','bytesIssued','returns','peakSlots')}
                  for r in main if r['group']=='travel'}
        arrival = []
        for r in handling:
            if r['edition']!=side or r['parts']!='3' or r['route'] not in ('start','relocate','revisit','fault'):
                continue
            arrival.append(dict(route=r['route'],phase=r['phase'],k=int(r['start']),
                revealMs=float(r['revealSinceRequestMs']) if r['revealSinceRequestMs'] else None,
                acceptedMs=float(r['acceptedSinceRequestMs']) if r['acceptedSinceRequestMs'] else None))
        result[side] = dict(includingSetup=totals, travel=travel, entries=arrival)
    return result


def topology():
    bound = read_json(RESULTS/'boundTopology16.json')
    proof = plan(PROOF)
    assert sorted(bound)==sorted(a+'/'+l for _,a,l in proof)
    result = {}
    for side in SIDES:
        jobs = [(a,l) for _,a,l in proof if (medium(a)=='base') == (side=='C16b')]
        steps = [v for a,l in jobs for v in bound[a+'/'+l]['steps']]
        result[side] = dict(jobs=len(jobs), updates=len(steps), underPressure=sum(bool(v['pressure']) for v in steps),
            edgePairs=sum(v['pairs'] for v in steps), submitted=sum(v['submitted'] for v in steps),
            maxHeightError=max(v['maxGuestY'] for v in steps))
        if side=='C16b':
            continue
        shades = [read_json(RESULTS/'shade17'/a/(l+'.json')) for a,l in jobs]
        frames = [f for r in shades for f in r['frames']]
        assert len(frames)==len(steps)
        assert sum(f['triangles'] for f in frames)==result[side]['submitted']
        d = [v['projection'] for v in frames if v['textured']]
        result[side].update(maxUV=max(f['maxUV'] for f in frames),maxSeam=max(f['maxSeam'] for f in frames),
            maxColorError=max(f['maxColorError'] for f in frames),
            **{k:sum(f[k] for f in frames) for k in ('badColors','badUV','badSeams','textured','repeated')},
            projection=dict(n=sum(s['n'] for s in d),over2=sum(s['over2'] for s in d),
                            over15=sum(s['over15'] for s in d),maximum=max(s['maximum'] for s in d)))
    return result


def view_groups(quality, allow_partial=False):
    """Report worst single views separately from the total ray count."""
    summaries = {}
    seen = set()
    for side in SIDES:
        dataset = {}
        for group in MAIN + ('regions',):
            records = [r for r in quality if r['parts'] == '3' and r['edition'] == side
                       and r['group'] == group and r['pop'] == 'shown']
            if not records and allow_partial:
                continue
            assert records
            tested = []
            for row in records:
                a, name = row['arm'], row['label']
                assert (a, name) not in seen
                seen.add((a, name))
                report = read_json(RESULTS / 'quality13' / a / (name + '.json'))['frames']['shown']
                for key in ('passed', 'failed', 'na', 'correct'):
                    assert report[key] == int(row[key])
                assert report['hits'] == int(row['rays'])
                if report['worst'] and report['worst'][2]:
                    step, count, hits = report['worst']
                    tested.append(dict(arm=a, label=name, step=step, correct=count, hits=hits,
                                       fraction=count/hits))
            fields = ('passed', 'failed', 'na', 'rays', 'correct', 'otherM1Passed', 'otherM1Failed')
            dataset[group] = dict(jobs=len(records), worst=min(tested,key=lambda p:p['fraction']),
                                  **{k:sum(int(r[k]) for r in records) for k in fields})
        if not allow_partial:
            counts = read_json(OUT / 'G95.json')[side]
            assert sum(dataset[g]['jobs'] for g in MAIN) == 52
            for key in ('passed','failed','na','correct','rays'):
                assert sum(dataset[g][key] for g in MAIN) == counts['hits' if key == 'rays' else key]
        summaries[side] = dataset
    return summaries


def paired_quality():
    """Compare both independent ray counts at exactly the main timed pairs."""
    def observations(arm, label):
        name = RESULTS/'rays'/arm/(label+'.json.gz')
        with gzip.open(name, 'rb') as f:
            obs = json.load(f)
        result = {v['k']:v for v in obs}
        assert len(result)==len(obs)
        return result

    total = Counter()
    for pair in table('paired'):
        if pair['group'] not in MAIN or pair['parts']!='3':
            continue
        a,b,label = pair['reference'], pair['arm'], pair['label']
        x,i = at(a,label)
        y,j = at(b,label)
        n = min(len(x), len(y))
        valid = (x[:n,2]==1) & (y[:n,2]==1) & (i[:n,2]!=np.void(bytes(16)))
        valid &= (i[:n]==j[:n]).all(axis=1)
        assert int(valid.sum())==int(pair['matched'])
        left,right = observations(a,label), observations(b,label)
        total['jobs']+=1
        for k in np.flatnonzero(valid):
            va,vb = left[k],right[k]
            assert not va['panel'] and not vb['panel']
            total['matched']+=1
            total['empty']+=int(not va['hits'] and not vb['hits'])
            for col in ('hits','good','full'):
                total[col+'Mismatch']+=int(va[col]!=vb[col])
            for side,v in zip(SIDES,(va,vb)):
                if not v['hits']:
                    continue
                total['scored'+side]+=1
                total['g95Failed'+side]+=int(v['good']*100<95*v['hits'])
                total['m1Failed'+side]+=int(v['full']*100<95*v['hits'])
    assert total['jobs']==52
    expected = read_json(OUT/'distributions.json')['mainMatched']
    assert all(total['matched']==expected[side]['n'] for side in SIDES)
    return dict(total)


def coverage():
    tests = plan(ORACLE)
    assert len(table('stream'))==len(tests)
    quality = [s for s in table('quality') if s['pop']=='shown']
    cells = {}
    for side in SIDES:
        byside = [r for r in quality if r['edition']==side]
        cells[side] = dict(maxSeam=max(float(r['maxSeam']) for r in byside),
            maxContact=max(float(r['maxContact']) for r in byside),
            failures={r['arm']+'/'+r['label']:int(r['failed']) for r in byside if int(r['failed'])},
            strictM1FailedMain=sum(int(r['otherM1Failed']) for r in byside if r['group'] in MAIN and r['parts']=='3'))
    return dict(oracleRuns=len(tests),mainG95=read_json(OUT/'G95.json'),checks=cells,viewGroups=view_groups(quality),
                matchedViews=paired_quality(),selectedCuts=topology(),contact=read_json(OUT/'contact.json'),
                visibility=read_json(OUT/'visibility-id17.json'),
                readmission=read_json(OUT/'readmission17.json'),
                eviction=columns(read_json(OUT/'returns.json'),'installs unique evictions rereads fineRereads mismatches'))


def imagery():
    r = read_json(OUT/'appearance17.json')
    lag = r['lag']
    i = lag['strideMetres'].index(32)
    periodicity = {s:{key:v[key][i] for key in ('comparisons','correlation','mad')}
                   for s,v in lag['observations'].items()}
    stills = {}
    for p in sorted((RESULTS/'visual17/stills').glob('*.json')):
        frame = read_json(p)
        item = dict(aligned=len(frame['matched']),k=frame['frame']['k'])
        probe = frame.get('probe')
        if probe and 'region' in probe:
            item['point']=columns(probe['reference'],'x y z cosine horizonDegrees blockerDistance blockerY heightAboveRay visible sky denseSky')
            item['luma']={key:v['luma'] for key,v in probe['region'].items()}
        stills[p.stem]=item
    films = read_json(OUT/'temporal17.json')
    assert len(stills)==19 and len(films)==15
    motion = read_json(OUT/'motion17.json')
    returns = read_json(OUT/'reappearance17.json')
    revisits = {k:{s:columns(v,'statistics selected evictedKeys evictedAndReadKeys outerPixels')
                   for s,v in pairs.items() if v['pairs']} for k,pairs in returns.items()}
    for side,v in revisits['revisit'].items():
        v['withoutActor']=returns['revisit'][side]['withoutActor']
    slopes = [r for r in read_json(OUT/'slopes17.json')['records']
              if r['scene'] in ('rocky','crest') and r['band'] in ('steep','extreme','balancedSteep')]
    assert len(slopes)==12
    return dict(periodicity32m=periodicity, slopeContrast=slopes, revisits=revisits,
                terrainOnlyCRC=columns(read_json(OUT/'returns-terrain.json'),'installs unique evictions rereads fineRereads mismatches'),
                edges=[columns(e,'size maxRGB') for e in r['edges']],
                photometry=read_json(OUT/'photometry17.json')['all'], stills=stills,
                sequences={k:columns(v,'start last step') for k,v in films.items()},
                surveys=motion['tests'],motionCounts=motion['counts'],
                motion={k:{m:motion[k][m] for m in ('all','near','step','pressure','arrival')}
                        for k in ('nominal','artificial','capChange')})


def receipt():
    report = dict(scope=SCOPE,seal=read_json(RESULTS/'seal17.json'),campaign=validate_jobs(),
        standalone=dict(C16b=boot(BASE,'minC'),C17=boot(WORK,'play17')),
        walkthrough=read_json(RESULTS/'tour17/summary.json'), map=geography(),
        timing=timing(), streaming=streams(), geometry=coverage(), imagery=imagery(),
        memory=columns(read_json(OUT/'memory.json'),'totals limits decomposition'))
    data = coarse(report)
    encoded = json.dumps(data,ensure_ascii=True,allow_nan=False)
    assert not any(token in encoded.lower() for token in ('bios', 'users/', 'users\\', ':\\', ':/'))
    save(OUT/'qualification17.json',data)
    print('Evidence',len(encoded),'bytes',sha(OUT/'qualification17.json'))


if __name__ == '__main__':
    receipt()
