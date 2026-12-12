"""Cross-check actual vertex submissions across the twenty paired witnesses."""
from collections import Counter
import gzip
import hashlib
import numpy as np
from cost17 import OUT, RESULTS, PARENT, PROOF, plan, read, read_json, companion, fingerprints, save, sha


def captured(arm, label, binding):
    folder = RESULTS / arm / label
    bound = binding[arm+'/'+label]
    assert bound['trace'] == sha(folder/'H6.bin.gz') and bound['xyz'] == sha(folder/'H6.xyz.gz')
    meta, _, rows = read(folder)
    keys = fingerprints(rows, companion(folder, rows, True))
    assert all(r['k']==i for i,r in enumerate(rows))
    shown = [i for i,r in enumerate(rows) if i>=meta['prepare'] and not (r['screen']&1)]
    visible = set(shown)
    start = next((i for i in shown if rows[i]['moved']>0), shown[0])
    witnesses = [r for r in rows if r['witness']]
    assert len(witnesses) == len(bound['steps'])
    shots = {}
    with gzip.open(folder/'H6.xyz.gz') as f:
        for r,proof in zip(witnesses, bound['steps']):
            k = r['k']
            assert k == proof['k'] and r['tri'] == proof['submitted']
            payload = f.read(48*r['tri'])
            assert len(payload) == 48*r['tri']
            if k not in visible:
                continue
            assert 'active' in r and 'plan' in r
            v = np.frombuffer(payload, '<f4').reshape(-1,4)
            assert np.isfinite(v).all() and (v[:,3] == 1).all()
            # Match the input records without consulting submitted counts,
            # vertex data, selected grid hashes or the output order.
            tags = (r['n'], r['cap'], r['pressure'], sorted(r['active'].tolist()))
            pose = {s:r[s] for s in ('x','z','eye','h','yaw','pitch','px','pz','actorY')}
            shots[k] = (keys[k], proof['gridXYZ'], payload, r['pressure'], tags, pose)
        assert not f.read(1)
    return shots, start, dict(visible=len(shots), total=len(witnesses),
                              trace=bound['trace'], xyz=bound['xyz'])


def compare(left, right, delta):
    # Compare copies of complete oriented triangles. Sorting removes only
    # a different order between triangles, retaining duplicates and winding.
    counts = Counter()
    pairs = []
    issues = []
    for k,(sig, grid, data, pressure, tags, before) in left.items():
        if k+delta not in right:
            continue
        counts['commonVisible'] += 1
        other, target, test, _, peer, after = right[k+delta]
        equal = sig == other
        if tags != peer or not equal[3]:
            counts['differentCutOrPlan'] += 1
            continue
        ordered = data == test
        same = ordered or np.array_equal(np.sort(np.frombuffer(data,'V48')),np.sort(np.frombuffer(test,'V48')))
        identical = grid == target
        strict = bool(equal.all())
        n = len(data)//48
        groups = ['cut']
        if equal[0] and equal[1] and equal[4]:
            groups.append('withPose')
        if strict:
            groups.append('strict')
        for group in groups:
            counts[group] += 1
            counts[group+'Triangles'] += n
            counts[group+'DifferentCounts'] += int(len(data)!=len(test))
            counts[group+'Pressure'] += int(bool(pressure))
            counts[group+'Ordered'] += int(ordered)
            counts[group+'Same'] += int(same)
            counts[group+'SameGrid'] += int(identical)
        pairs.append([k,k+delta,int(strict),int(bool(pressure)),n,int('withPose' in groups)])
        if not same or not identical:
            issues.append(dict(k=k, peer=k+delta, sameGrid=identical, sameTriangles=bool(same),
                               counts=[n,len(test)//48], before=before, after=after, sameCamera=bool(equal[0]),
                               parent=hashlib.sha256(data).hexdigest(), new=hashlib.sha256(test).hexdigest()))
    return dict(offset=delta, counts=dict(counts), pairs=pairs, differences=issues)


def check():
    source = RESULTS/'boundTopology16.json'
    binding = read_json(source)
    totals = {'sameStep':Counter(), 'firstMotion':Counter()}
    jobs = {}
    for _,a,label in plan(PROOF):
        if a not in PARENT:
            continue
        b = PARENT[a]
        left, i, before = captured(a, label, binding)
        right, j, after = captured(b, label, binding)
        tag = a+'/'+label
        rec = dict(test=b, parent=before, candidate=after)
        for key, offset in [('sameStep',0),('firstMotion',j-i)]:
            obj = compare(left,right,offset)
            totals[key].update(obj['counts'])
            rec[key] = obj
        jobs[tag] = rec
    assert len(jobs)==20
    report = dict(source=sha(source), totals={k:dict(v) for k,v in totals.items()}, jobs=jobs)
    save(OUT/'streamcheck17.json',report)
    for k,v in totals.items():
        print(k,dict(v),flush=True)


if __name__ == '__main__':
    check()
