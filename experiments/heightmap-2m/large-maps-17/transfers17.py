"""Verify the separate optical buffer trials including actual capped streams."""
import gzip
import sys
import numpy as np
from visual17 import q, replay
from cost17 import RESULTS, WORK, read, read_json, sha, save, aggregate
from ledger17 import process
from aligned17 import offsets
from riseprobe17 import PAIRS, manifest

GROUPS={'rise':('rise','directionB'), 'growth':('move','directionC'), 'inline':('fold','directionD'),
        'indexed':('list','directionE')}
DEST=RESULTS/'tables'
METRICS='n mean p95 p99 peak late lost over10 pressure packMean overAlignment2'.split()


def proof(arm):
    path=RESULTS/arm/'nw-40-w_10_1_3'
    source=read_json(RESULTS/'shade17'/arm/(path.name+'.json'))
    assert sha(path/'H6.xyz.gz')==source['xyz']
    assert sha(path/'H6.bin.gz')==source['trace']
    assert sha(path/'H17.bin.gz')==source['evidence']
    witnesses=[r for r in read(path)[2] if r['witness']]
    assert len(witnesses)==len(source['frames'])
    sim=replay()
    maximum=0
    with gzip.open(path/'H6.xyz.gz') as f:
        for record,sample in zip(witnesses,source['frames']):
            assert record['k']==sample['k'] and record['tri']==sample['triangles']
            assert not (sample['badColors'] or sample['badUV'] or sample['badSeams'])
            plane=np.frombuffer(f.read(record['tri']*48),'<f4').reshape(-1,3,4)
            measured=q.rebuild(sim,record,plane)
            maximum=max(maximum,measured['maxY'])
        assert not f.read(1)
    return dict(steps=len(witnesses),pressure=sum(bool(r['pressure']) for r in witnesses),
                triangles=sum(r['tri'] for r in witnesses),maxHeightError=maximum,
                xyz=source['xyz'],attributes=source['evidence'])


def brief(data):
    return {k:data[k] for k in METRICS}


def report(name):
    prefix,win=GROUPS[name]
    cases=read_json(DEST/(name+'Cost.json'))
    images=read_json(DEST/(name+'Pixels.json'))
    assert not images['change'] and images['aligned']>=480 and images['sustained']>0
    rows={}
    high=[]
    runs=[]
    for a,b,l in PAIRS:
        b=b.replace('rise',prefix)
        r=cases[l]
        for c in (a,b):
            recorded=read_json(RESULTS/c/l/'run.json')
            assert recorded['elf']==read_json(RESULTS/c/'build.json')['elf']
            assert recorded['disc']==manifest()['discs']['candidate']['sha256']
            if c==a:assert recorded['elf']==manifest()['programs'][c]['elf']['sha256']
            assert read_json(DEST/'steps'/c/(l+'.json'))['trace']==sha(RESULTS/c/l/'H6.bin.gz')
            log=(WORK/'runs'/c/l/'emulog.txt').read_text(errors='replace')
            if '(VMManager) Pausing...' in log:runs.append(c+'/'+l)
        rows[l]={k:{s:brief(z) for s,z in r[k].items()} for k in ('all','exact','sustained') if k in r}
        if l.startswith('nw-') and l.endswith('_0'):
            x,y,exact,bounded,meta=offsets(a,b,l)
            assert meta==r['match'] and meta['exact']==r['exact']['before']['n']
            high.append((x[exact],y[exact]))
    assert len(high)==2
    nw=[brief(aggregate(np.concatenate([pair[i] for pair in high]))) for i in range(2)]
    old,new=nw
    threshold=(5*new['over10']<=4*old['over10']) or (new['p99']<=old['p99']-.4)
    memory=process(prefix+'Play','nw-40-mem_10_1_3')
    output=dict(loaded=memory['loaded'],heap=memory['heap'],process=memory['process'],
        profile='Two exact NW terrain pairs. An improvement is 20 percent fewer updates above 10 ms or a 0.4 ms lower pooled p99. Also require no material regressions.',
        cases=rows,pooled=nw,paused=runs,worthwhileByTiming=bool(threshold),proof=proof(prefix+'Check'),
        optical={k:v for k,v in images.items() if k!='frames'},
        programs={a:read_json(RESULTS/a/'build.json')['elf'] for a in
                  ['C17','X17','directionA',win,*(prefix+v for v in ('NW','X','Play','Check'))]})
    print(name,output['loaded'],output['optical'],output['proof']['steps'],
          [(v['over10'],round(v['p99'],4)) for v in nw],threshold,flush=True)
    return output


if __name__=='__main__':
    args=sys.argv[1:] or list(GROUPS)
    table={k:report(k) for k in args}
    if set(args)==set(GROUPS):save(DEST/'transfers17.json',table)
