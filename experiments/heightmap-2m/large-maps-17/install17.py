"""Separate optical events on paired steps. No change to either timing population."""
from collections import defaultdict
import csv
import numpy as np
from cost17 import MAIN, OUT, RESULTS, NONE, at, read_json, sc, series, save


def events(arm, label):
    stream = read_json(RESULTS/'stream13'/arm/(label+'.json'))
    by_step = {r[0]: tuple(r[1:]) for r in stream['events']}
    assert len(by_step) == len(stream['events'])
    return by_step


def summarize(x, y):
    if not len(x):
        return dict(n=0)
    def stage(key):
        a,b = x[:,sc(key)],y[:,sc(key)]
        return dict(a=float(a.mean()), b=float(b.mean()), delta=float((b-a).mean()),
                    a95=float(np.percentile(a,95)), b95=float(np.percentile(b,95)),
                    a99=float(np.percentile(a,99)), b99=float(np.percentile(b,99)),
                    maxA=float(a.max()), maxB=float(b.max()))
    return dict(n=len(x),io=stage('io'),service=stage('service'),
        totalExtraIO=float((y[:,sc('io')]-x[:,sc('io')]).sum()),
        over10A=int((x[:,sc('service')]>10).sum()),over10B=int((y[:,sc('service')]>10).sum()),
        lostA=int(x[:,sc('miss')].sum()),lostB=int(y[:,sc('miss')].sum()))


def measure():
    with (OUT/'paired.csv').open(encoding='utf-8-sig',newline='') as f:
        rows = list(csv.DictReader(f))
    strata = defaultdict(lambda:defaultdict(list))
    detail = []
    counts = defaultdict(int)
    for row in rows:
        a,b,l = row['reference'],row['arm'],row['label']
        parts = int(row['parts'])
        if parts == 3 and row['group'] in MAIN:
            group = 'main'
        elif not parts and row['group'] in (*MAIN,'terrain'):
            group = 'terrain'
        else:
            continue
        counts[group] += 1
        x,i = at(a,l)
        y,j = at(b,l)
        n = min(len(x), len(y))
        valid = (x[:n,2]==1) & (y[:n,2]==1) & (i[:n,2]!=np.void(bytes(16)))
        valid &= (i[:n]==j[:n]).all(axis=1)
        assert int(valid.sum()) == int(row['matched'])
        e1,e2 = events(a,l),events(b,l)
        classification = np.full(n,'quiet',dtype='U16')
        # A quiet step may still be polling. Require the same busy state.
        classification[x[:n,sc('busy')]!=y[:n,sc('busy')]] = 'different'
        for k in sorted(e1.keys() | e2.keys()):
            if k>=n or not valid[k]:
                continue
            r,s = e1.get(k),e2.get(k)
            # Issue, completion, slot, victim, generation, cancellation,
            # invalid and late markers must agree. Sector counts may differ.
            if not r or not s or r[:-1]!=s[:-1] or any(r[5:8]) or x[k,sc('busy')]!=y[k,sc('busy')]:
                classification[k] = 'different'
                continue
            assert len(r)==9
            assert (r[1]!=NONE)==bool(x[k,sc('installed')])==bool(y[k,sc('installed')])
            assert (r[0]!=NONE)==bool(x[k,sc('reads')])==bool(y[k,sc('reads')])
            if r[1]==NONE:
                classification[k] = 'issue' if r[0]!=NONE else 'different'
                continue
            if r[2]==NONE:
                classification[k] = 'different'
                continue
            classification[k] = 'install'
            record = dict(group=group, reference=a, arm=b, label=l, k=k, page=int(r[1]),
                level=int(r[1]>>24), slot=int(r[2]), victim=int(r[3]), generation=int(r[4]),
                issue=int(r[0]), issuedBytesA=int(r[8]), issuedBytesB=int(s[8]))
            for name in ('io','service','align','bake','pack','uv','send'):
                for suffix,z in [('A',x),('B',y)]:
                    record[name+suffix] = float(z[k,sc(name)])
            detail.append(record)
        for tag in ('all','install','issue','quiet','different'):
            take = valid if tag=='all' else valid & (classification==tag)
            if tag=='quiet':
                for z in (x,y):
                    assert not z[:n][take][:,[sc('installed'),sc('reads')]].any()
            strata[group][tag].append((x[:n][take],y[:n][take]))
    assert counts=={'main':52,'terrain':17},counts
    result = {}
    for group,subsets in strata.items():
        metrics = {}
        for tag,items in subsets.items():
            left,right = zip(*items)
            metrics[tag] = summarize(np.concatenate(left),np.concatenate(right))
        other = [m for name,m in metrics.items() if name!='all']
        assert sum(m['n'] for m in other)==metrics['all']['n']
        assert abs(sum(m.get('totalExtraIO',0) for m in other)-metrics['all']['totalExtraIO'])<1e-6
        assert metrics['install']['n']==sum(r['group']==group for r in detail)
        result[group]=metrics
        for tag,m in metrics.items():
            print(group,tag,m['n'],*[round(m['io'][k],5) for k in ('a','b','delta')] if m['n'] else [])
    exact = read_json(OUT/'distributions.json')['mainMatched']
    for side,key in [('C16b','a'),('C17','b')]:
        assert result['main']['all']['n']==exact[side]['n']
        assert abs(result['main']['all']['io'][key]-exact[side]['ioMean'])<1e-7
    series(OUT/'install17.csv',detail)
    save(OUT/'install17.json',dict(pairs=dict(counts),paired=result,
        metric='Guest ms for plan, order, optical service including any decode and install. The drive overlaps frames.'))


if __name__=='__main__':
    measure()
