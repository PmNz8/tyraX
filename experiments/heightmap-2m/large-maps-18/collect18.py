"""Cross-check one preserved optical trace at a time, optionally alongside the serial player."""
from paths18 import *
from campaign18 import TIMED,PROOF,plan,complete,CONTROLS
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
import inspect
import cost17,observe18
from functools import lru_cache

@lru_cache(maxsize=1)
def evaluator():
    # Keep the stage 17 cost definitions, controls, absolute populations
    # and fingerprints. The physical transfer size is now a function of level.
    source=inspect.getsource(cost17.check_one)
    before="if novel and r['start']!=NONE:assert r['bytes']==18432"
    after="if r['start']!=NONE:assert r['bytes']==(34816 if 'pages18' in b and (r['start']>>24) in (2,4,5,6) else 18432)"
    assert source.count(before)==1
    scope=dict(vars(cost17))
    exec(compile(source.replace(before,after),'<cost18>','exec'),scope)
    return scope['check_one']

def checked(a,l):return RESULTS/'complete18'/a/(l+'.json')

def process(g,a,l):
    root=RESULTS/a/l
    out=checked(a,l)
    if out.exists():
        assert doc(out)['trace']==sha(root/'H6.bin.gz')
        return
    timed=g in TIMED
    if timed:evaluator()(a,l)
    observe18.inspect_run(a,l)
    if g in PROOF:
        import bind18
        bind18.verify(a,l)
    if timed and a not in CONTROLS and l.endswith('_3'):
        # The ray cache may reuse a previous score. Contact walks need
        # actual vertices in their own simulator for every requested cut.
        observe18.oracle.q.rebuild=observe18.oracle.original_rebuild
        import contact17,supply18
        contact17.check(a,l)
        supply18.coverage(a,l)
    check=doc(RESULTS/'verified18'/a/(l+'.json'))
    save(out,dict(trace=check['trace'],job=sha(root/'run.json')))
    print('Collected',g,a,l,flush=True)

def work(groups,watch=False):
    observe18.initialize()
    workers=int(os.environ.get('H18_WORKERS','3'))
    pending=[(g,a,l)for g,a,l in plan(groups) if not checked(a,l).is_file()]
    failed=[]
    # Results are considered ready only after the actual guest receipt and
    # all independent side logs exist. Never infer success from a directory.
    with ProcessPoolExecutor(max_workers=workers) as pool:
        active={}
        while pending or active:
            stop=(WORK/'stop-queue').exists()
            if not stop:
                for job in list(pending):
                    if len(active)>=workers:break
                    g,a,l=job
                    if complete(a,l):
                        pending.remove(job)
                        active[pool.submit(process,g,a,l)]=job
            if active:
                done,_=wait(active,timeout=5,return_when=FIRST_COMPLETED)
                for f in done:
                    job=active.pop(f)
                    try:f.result()
                    except Exception:
                        import traceback
                        failed.append(job)
                        print('Problem',job,flush=True)
                        traceback.print_exc()
            elif stop or not watch:break
            else:time.sleep(4)
    print('Unstarted',len(pending),'problems',failed,flush=True)
    if failed:raise SystemExit(2)

if __name__=='__main__':
    args=[x for x in sys.argv[1:]if not x.startswith('--')]
    work(args or TIMED+PROOF,'--watch' in sys.argv)
