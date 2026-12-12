"""Independent FP32 ray replay and post-cap topology in a separate process."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from collections import defaultdict
import sqlite3,os,sys,time
from pathlib import Path
from matrix17 import ORACLE,PROOF,plan,ready,WORK,RESULTS,read_json,save,medium
from observe16 import oracle
from bake17 import sha,MASTER,ORIGINAL

def complete(a,l):
    return ((RESULTS/'rays'/a/(l+'.json.gz')).is_file()
            and all((RESULTS/d/a/(l+'.json')).is_file() for d in ('stream13','quality13','timing14','verified17')))

def score(sim,r,n,diagnose):
    answer=oracle.scored(sim,r,n,diagnose)
    # The legacy error classifier asks uncut() for the reason a ray failed.
    # Always return to the selected cut before asking for topology.
    if r['witness'] and r['pressure']:
        oracle.original_rebuild(sim,r,None)
        sim.loadedKey=oracle.geometry_key(r,sim.media.cache)
    return answer

def observe(jobs):
    for a,l in jobs:
        oracle.observe13.score=score
        oracle.q.rebuild=oracle.rebuilt
        oracle.activity.clear()
        oracle.observe13.run(a,l)
        result=oracle.stream13.audit(a,l)
        if medium(a)!='base':
            size=result['stats'].get('issues',0)*18432
            assert result['bytesIssued']==size
            result.update(meta='One 18,432-byte combined height and colour record per issue, including padding. Zero-based steps.',
                          bytesRequestedPayload=size)
            save(RESULTS/'stream13'/a/(l+'.json'),result)
        oracle.timing14.reduce(a,l)
        save(RESULTS/'verified17'/a/(l+'.json'),dict(trace=sha(RESULTS/a/l/'H6.bin.gz'),counts=oracle.activity))
        print('Checked',a,l,oracle.activity,flush=True)

def verify(groups):
    import topology16
    oracle.q.rebuild=oracle.original_rebuild
    jobs=plan(groups)
    assert all(complete(a,l) for g,a,l in jobs)
    topology16.verify(jobs)

def main(groups,watch,workers):
    assert sha(MASTER)=='f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30'
    assert sha(ORIGINAL)=='71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23'
    with sqlite3.connect(WORK/'ray-cache.sqlite') as db:
        db.execute('pragma journal_mode=WAL')
        db.execute('create table if not exists rays(key blob primary key,data text) without rowid')
    ordered=plan(groups)
    pending=[(a,l) for g,a,l in ordered if not complete(a,l)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        while pending:
            batch=defaultdict(list)
            for a,l in pending:
                if ready(a,l) and (len(batch)<2*workers or l in batch):batch[l].append((a,l))
            if batch:
                future={pool.submit(observe,items):items for items in batch.values()}
                for task in as_completed(future):
                    task.result()
                    for job in future[task]:pending.remove(job)
                print('Remaining',len(pending),'of',len(ordered),flush=True)
            elif not watch or (WORK/'stop-observer').exists():break
            else:time.sleep(5)
    print('Pending',len(pending),pending[:3],flush=True)

if __name__=='__main__':
    args=[x for x in sys.argv[1:] if not x.startswith('--')]
    if '--bind' in sys.argv:verify(args or PROOF)
    else:main(args or ORACLE,'--watch' in sys.argv,int(os.environ.get('H17_WORKERS','4')))
