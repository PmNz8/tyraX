"""Follow the three outliers in the visible representative C17c pass.

Measurements in a new recovery and two separate diagnostic draws stay
outside the primary timing and the earlier frozen confirmation sample.
"""
import argparse
from pathlib import Path
import numpy as np
from matrix17 import medium, ready, run17
from south17 import OUT, PROBE, WORK, RESULTS, metadata, read_json, save, sha, identify, produce
from southreview17 import marked, same, paths16, stats16, companion, read, GAME, MS, series

NEW = {'vOld17': ('control17','base'), 'vNew17': ('X17','candidate')}
SITES = [('dense-q1_10_1_3',114),('reveal-q1_10_1_3',164),('shuttle-q2_10_1_3',208)]
LABEL, STEP = SITES[1]
# Use the same post-flip probe and scope only one target. The two
# surrounding markers establish order relative to the emulator's log.
START = b'if(route=='
def diagnostic():
    first = PROBE.index(START)
    stop = PROBE.index(b'printf(', first)
    position = PROBE.index(b'const bool southA=',stop)
    finish = PROBE.index(b'auto checkSouth=',position)
    return (PROBE[:first]+b'if(route==63&&k>=160&&k<=168){\n            '+
            PROBE[stop:position]+b'if(k==164){\n                '+PROBE[finish:])


def validate():
    return identify(NEW,diagnostic())


def prepare():
    metadata()
    for arm,(original,_) in NEW.items():
        if not (WORK/'builds'/arm/'build.json').is_file():
            produce(arm,original,diagnostic())
    proof=validate()
    save(OUT/'village17-source.json',proof)
    print(proof)


def run(arm,label,disc):
    if not ready(arm,label):
        run17.job(disc,arm,label)
    assert ready(arm,label)


def additional(main):
    assert WORK.resolve()!=main and WORK.name=='final'
    for name in ('seal17.json','host-tools17.json'):
        assert read_json(main/'results'/name)==read_json(RESULTS/name)
    # Reverse the order of the original pairs on the confirmation pass.
    primary=read_json(main/'results/matrix17.json')
    for label,_ in SITES:
        pair=[arm for g,arm,l in primary if l==label and g=='world']
        assert pair==[arm for g,arm,l in run_plan() if l==label and g=='world']
        assert len(pair)==2 and set(pair)=={'CX','X17'}
        for arm in reversed(pair):
            print(arm,label,flush=True)
            run(arm,label,medium(arm))


def run_plan():
    from matrix17 import TIMED,plan
    return plan(TIMED)


def acquire():
    assert read_json(OUT/'village17-source.json')==validate()
    for arm,(_,dvd) in NEW.items():
        run(arm,LABEL,dvd)


def inspect(root,arm,label,k,program):
    file=root/'results'/arm/label
    job=read_json(file/'run.json')
    assert job['elf']==program and '-elf' in job['flags'] and job['hostfs'] and not job['pine']
    log=(root/'runs'/arm/label/'emulog.txt').read_text(errors='replace')
    path=file/'H6.bin.gz'
    meta,_,frames=read(file)
    saved=(paths16.RESULTS,stats16.RESULTS)
    try:
        paths16.RESULTS=stats16.RESULTS=file.parent.parent
        actors=companion(file,frames,True)
    finally:
        paths16.RESULTS,stats16.RESULTS=saved
    here=frames[k]
    assert here['k']==k and k>=meta['prepare'] and not here['screen']&1
    state=frames[k-1:k+1],actors['history'][k-1:k+1]
    obs=dict(elf=program,disc=job['disc'],trace=sha(path),paused=log.count('(VMManager) Pausing...'),
        **{v:here[v] for v in ('x','z','px','pz','eye','tri','submitted','n0','n1','n2','moved','start','done')},
        service=here['service']/MS,align=here['align']/MS,other=(here['service']-here['align'])/MS,
        late=here['service']>GAME*MS, lost=max(0,round(here['interval']/MS/GAME)-1),
        peakNear=max(r['service'] for r in frames[k-3:k+4])/MS)
    visible=[r for r in frames[meta['prepare']:] if not r['screen']&1]
    obs['delays']=[dict(k=r['k'],service=r['service']/MS,align=r['align']/MS,
                       lost=max(0,round(r['interval']/MS/GAME)-1),
                       tri=r['tri'],start=r['start'],done=r['done'])
                   for r in visible if r['service']>GAME*MS or
                       (r['k'] and round(r['interval']/MS/GAME)>1)]
    if arm in NEW:
        obs.update(marked(log,here))
    else:
        xs=np.array([r['service']/MS for r in visible])
        obs['visible']=dict(n=len(visible),late=int((xs>GAME).sum()),peak=float(xs.max()),
            lost=sum(max(0,round(r['interval']/MS/GAME)-1) for r in visible if r['k']),
            mean=float(xs.mean()),p95=float(np.percentile(xs,95)),p99=float(np.percentile(xs,99)))
    return state,job,obs


def measure(main,repeat,prior):
    assert repeat and len({WORK.resolve(),main,repeat,*prior})==3+len(prior)
    assert read_json(OUT/'village17-source.json')==validate()
    primary=read_json(main/'results/seal17.json')
    assert primary==read_json(repeat/'results/seal17.json')
    checks=validate()
    points=[]
    for label,k in SITES:
        records={}
        fixed=None
        for root in [main,repeat,*prior,WORK]:
            guest=root==WORK
            if guest and label!=LABEL:
                continue
            folder=main if guest else root
            seal=read_json(folder/'results/seal17.json')
            m=read_json(folder/'results/regenerated17.json')
            assert m['source']==seal['source']
            for arm in (NEW if guest else ('CX','X17')):
                if guest:
                    program=checks[arm]['elf']
                    disc=checks[arm]['disc']
                else:
                    disc=medium(arm)
                    program=(m['base'][arm] if disc=='base' else m['programs'][arm]['elf'])['sha256']
                s,j,r=inspect(root,arm,label,k,program)
                assert j['disc']==(m['base']['disc'] if disc=='base' else m['discs']['candidate'])['sha256']
                if not fixed:fixed=s,j
                assert all(j[u]==fixed[1][u] for u in ('profile','application','bios','cpu','speed','gs','config'))
                r['matched']=same(fixed[0],s,True)
                name='primary' if root==main else 'repeat' if root==repeat else 'probe' if guest else seal['source'][:10]
                key=name+'/'+arm
                assert key not in records
                records[key]=r
                print(label,k,key,r['matched'],round(r['service'],3),round(r['align'],3),
                      r.get('firstPrograms'),[round(v,3) for v in r.get('repeatWait',[])],flush=True)
        points.append(dict(label=label,k=k,observations=records))
    report=dict(source=primary['source'],checks=checks,points=points,
                scope='Three selected visible outliers. The two probe processes are outside timing.')
    save(OUT/'village17.json',report)
    series(OUT/'village17.csv',[dict(label=v['label'],k=v['k'],job=n,**{k:a for k,a in r.items() if k not in ('visible','delays')})
            for v in points for n,r in v['observations'].items()])


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('main',type=Path)
    args.add_argument('operations',nargs='+',choices=['prepare','acquire','repeat','measure'])
    args.add_argument('--confirmation',type=Path)
    args.add_argument('--earlier',nargs='*',type=Path,default=[])
    a=args.parse_args()
    base=a.main.resolve()
    for op in a.operations:
        if op=='repeat':
            additional(base)
            continue
        assert WORK.name=='focus17' and WORK.resolve()!=base
        if op=='prepare':prepare()
        elif op=='acquire':acquire()
        elif op=='measure':
            measure(base,a.confirmation.resolve(),[v.resolve() for v in a.earlier])
