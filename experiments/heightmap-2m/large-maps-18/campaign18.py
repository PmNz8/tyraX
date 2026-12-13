"""One optical guest at a time. Never include a capture in a timing population."""
from paths18 import *
import collections
import matrix17,lab16
from return18 import STILLS
BASELINES={'C17':'standard18','X17':'third18','light17':'tour18','trip17':'trip18','return17':'back18'}
WITNESS={'proof17':'proof18','verifyLight':'witness18','verifyX':'proofX18'}
MINIMAL={'play17':'play18','minX17':'minX18'}
PAIRS={v:k for k,v in BASELINES.items()}
PAIRS.update(woods18='control18',loop18='loopC')
CONTROLS=list(BASELINES)+['control18','loopC']
MAIN=matrix17.rollup16.TIMED
BIOMES='oak oaksky crowns meadow field glade spruce shadow pineair summit pineview open birch valley flight talus treeline frost hillfort thorn icewalk surge runnel'.split()
STRESS='thicket tangle cedar scarp moss shale oakland marketspin downspin warpturn firtwist secturn oak20 oak40'.split()
SPLIT='thicket tangle marketspin warpturn oakland downspin oak40'.split()
ROOTS='oak oaksky meadow field spruce icewalk thorn frost scarp shale surge tangle marketspin secturn warpturn oakland downspin'.split()
RANGE='emerald deep beyond gorge horns rift east spine ridge far1100 far1300 far1500 far1750'.split()
FILMS='oak field meadow thorn crowns pineair surge runnel marketspin downspin oakland warpturn secturn oak20 oak40 frost icewalk shale thicket'.split()
STILL='spruce summit open pineview scarp glade shadow valley talus treeline hillfort tangle cedar firtwist moss'.split()
MOVIES=('films','views','bands','returns')
TIMED=matrix17.TIMED+('biomes','load','split','return')
PROOF=matrix17.PROOF+('roots',)
HEAP=('memory','optical')
ALL=TIMED+PROOF+HEAP+MOVIES
def legacy(l):
    # The stage 16 parser uses the first token of the label. Retain the
    # lower-level driver's east-40 and ridge, and the original village tours.
    word=l.split('-')[0]
    if word in ('east','ridge','shale','valley','shadow'):
        return word+'17'+l[len(word):]
    return l

def group(g):
    if g in matrix17.ORACLE+HEAP:
        for _,a,l in matrix17.plan((g,)):
            if a in BASELINES:
                # The full timed C17c already isolates the entire new layer
                # with the original dragon and buildings still present.
                if l.endswith('_1'):continue
                yield a,legacy(l)
                yield BASELINES[a],legacy(l)
            elif a in WITNESS:yield WITNESS[a],legacy(l)
            elif a in MINIMAL:
                if not l.endswith('_1'):yield MINIMAL[a],legacy(l)
    elif g in ('biomes','load','split','films','views'):
        names={'biomes':BIOMES,'load':STRESS,'split':SPLIT,'films':FILMS,'views':STILL}[g]
        for i,name in enumerate(names):
            end={'split':'_0','films':'_3_1003','views':'_3_1025'}.get(g,'_3')
            case=name+'-q1_10_1'+end
            for arm in (('control18','woods18')if i%2==0 else ('woods18','control18')):yield arm,case
    elif g=='return':
        for a in ('loopC','loop18'):yield a,'roundwood-n9225_10_1_3'
    elif g=='returns':
        for l in STILLS:yield 'loop18',l
    elif g=='roots':
        for name in ROOTS:yield 'witness18',name+'-w_10_1_3'
        yield 'proof18','pressure-w_10_1_3'
    elif g=='bands':
        for name in RANGE:
            for a in ('bandsOn','bandsOff'):yield a,name+'-n228_10_1_3_1004'
    else:raise KeyError(g)

def plan(groups=ALL):
    jobs=[(g,a,l) for g in groups for a,l in group(g)]
    assert len(set((a,l) for g,a,l in jobs))==len(jobs)
    return jobs
def registry():
    import run18
    cases={}
    for g,a,l in plan():
        witness=g in PROOF
        c=lab16.config(l,witness)
        route,tri,_,frames,preroll,verify,chase,parts,policy,photo=map(int,c.split())
        assert (g in MOVIES)==(photo!=0)
        assert bool(verify)==witness and tri==7168 and policy==10
        assert (route>=98)==(g in ('biomes','load','split','roots','films','views','return','returns') and
                             not l.startswith('pressure')or g=='bands' and not l.startswith('far'))
        cases[a+'/'+l]=dict(group=g,arm=a,test=l,config=c,steps=frames+preroll,
            role='control' if a in CONTROLS else 'ablation' if a=='bandsOff' else 'candidate')
    # Compare against an unmodified parser from the parent, including the
    # cold and long drivers. No guest launch can silently select a new route.
    import subprocess
    spec=[(l,g in matrix17.PROOF) for g,a,l in matrix17.plan(matrix17.ORACLE+HEAP)
          if (a in BASELINES or a in WITNESS or a in MINIMAL) and not l.endswith('_1')]
    command='import sys,json,matrix17,lab16;print(json.dumps({l:lab16.config(l,w)for l,w in json.load(sys.stdin)}))'
    parent=json.loads(subprocess.check_output([sys.executable,'-S','-B','-c',command],input=jsonbytes(spec)))
    for l,w in spec:assert parent[l]==lab16.config(legacy(l),w),l
    save(RESULTS/'campaign18.json',cases)
    for g in ALL:
        items=[q for q in cases.values()if q['group']==g]
        print(g,len(items),sum(q['steps']for q in items))
    print(len(cases),'jobs',sum(q['steps']for q in cases.values()),'updates',len(spec),'legacy checks')
    return cases

def complete(a,l):
    if not matrix17.ready(a,l):return False
    root=RESULTS/a
    meta=doc(root/'build.json')
    if 'pages18' in meta and meta['logger'] and not (root/l/'H18.bin.gz').is_file():return False
    if meta['validation'] and l.endswith('_3') and not (root/l/'H18.sites.gz').is_file():return False
    return True

def execute(groups,partition=None):
    import run18
    cases=doc(RESULTS/'campaign18.json')
    items=plan(groups)
    for i,(g,a,l) in enumerate(items):
        if partition is not None and not partition(i,g,a,l):continue
        if complete(a,l):continue
        if (WORK/'hold18').exists():raise SystemExit('Paused before '+g+' '+a+' '+l)
        print(f'{i+1}/{len(items)}',g,a,l,flush=True)
        run18.job('original' if a in CONTROLS else 'candidate',a,l)
        assert complete(a,l),(a,l)
        folder=RESULTS/a/l
        actual=doc(folder/'run.json')
        assert actual['config']==cases[a+'/'+l]['config']
        if (folder/'H18.bin.gz').is_file():
            from measure18 import EXTENDED,gzip,np
            v=np.frombuffer(gzip.decompress((folder/'H18.bin.gz').read_bytes()),EXTENDED)
            if v['overflow'].max():raise RuntimeError(('Capacity',a,l,int(v['overflow'].sum())))
            print('EE peak vertices',int(v['leafV'].max()),int(v['stoneV'].max()),'sprites',int(v['gif'].max()),flush=True)
        if g in TIMED:
            stats=doc(RESULTS/'stats16'/a/(l+'.json'))
            assert not (stats['dropped'] or stats['reduced'])
            if l.endswith('_3'):
                p=stats['pop']['visible']
                if p['n']>120 and p['service']['p99']>1001/60:
                    raise RuntimeError(('Review P99',a,l,p['service']))
    print('Complete',groups,flush=True)

if __name__=='__main__':
    args=sys.argv[1:]
    if args==['plan']:registry()
    elif args==['status']:
        for g in ALL:
            jobs=list(group(g));print(g,sum(complete(a,l)for a,l in jobs),len(jobs))
    else:execute(args or ALL)
