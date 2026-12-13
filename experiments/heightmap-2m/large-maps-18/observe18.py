"""Independent post-budget replay, with an explicit size check per optical level."""
from paths18 import *
import inspect,sqlite3
from concurrent.futures import ProcessPoolExecutor,as_completed
from observe17 import oracle,score
import lab16

def initialize():
    assert WORK==oracle.WORK and RESULTS==oracle.RESULTS
    with sqlite3.connect(WORK/'ray-cache.sqlite') as db:
        db.execute('pragma journal_mode=WAL')
        db.execute('create table if not exists rays(key blob primary key,data text) without rowid')

def stream(arm,label):
    # The observer models keys, suppliers and slot ownership. The only
    # format-dependent check concerns the byte count for an issued request.
    source=inspect.getsource(oracle.stream13.audit)
    old='assert r["bytes"] in (18432,20480)'
    new='assert r["bytes"] == (34816 if extended and start>>24 in (2,4,5,6) else 18432)'
    assert source.count(old)==1
    mark='meta="Times are zero-based update indices. A requested data page has 16,960 payload bytes. Optical bytes include sector padding."'
    assert source.count(mark)==1
    source=source.replace(old,new).replace(mark,'meta="Zero-based updates. One terrain request includes colour and any cover, including optical padding."')
    source=source.replace('bytesRequestedPayload=16960*total["issues"]','bytesRequestedPayload=issued')
    extended='pages18' in doc(RESULTS/arm/'build.json')
    scope=dict(vars(oracle.stream13),extended=extended)
    exec(compile(source,'<stream18>','exec'),scope)
    return scope['audit'](arm,label)

def inspect_run(arm,label):
    record=RESULTS/arm/label
    final=RESULTS/'verified18'/arm/(label+'.json')
    if final.exists():
        assert doc(final)['trace']==sha(record/'H6.bin.gz')
        return
    oracle.observe13.score=score
    oracle.q.rebuild=oracle.rebuilt
    oracle.activity.clear()
    oracle.observe13.run(arm,label)
    q=doc(RESULTS/'quality13'/arm/(label+'.json'))
    assert q['source']==sha(record/'H6.bin.gz')
    data=stream(arm,label)
    oracle.timing14.reduce(arm,label)
    save(final,dict(trace=q['source'],counts=oracle.activity,
                    rays=sha(RESULTS/'rays'/arm/(label+'.json.gz')),observed=q['observed'],
                    issued=data['bytesIssued'],slots=data['maxSlots']))
    print('Checked',arm,label,q['observed'],q['frames']['shown']['failed'],data['maxSlots'],flush=True)

def inspect_jobs(items,workers=2):
    initialize()
    if workers==1:
        for a,b in items:inspect_run(a,b)
        return
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs={pool.submit(inspect_run,a,l):(a,l) for a,l in items}
        for f in as_completed(jobs):
            try:f.result()
            except Exception:
                print('Failed',jobs[f],flush=True);raise

def labels(specs):
    for spec in specs:
        arm,*tests=spec.split(':')
        for label in tests:yield arm,label

if __name__=='__main__':
    inspect_jobs(list(labels(sys.argv[1:])),int(os.environ.get('H18_WORKERS','2')))
