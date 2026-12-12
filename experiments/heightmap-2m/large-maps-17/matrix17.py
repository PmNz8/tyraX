"""Serial optical qualification. Each route is an independent nominal guest."""
from collections import Counter
import sys
import run17
import rollup16
import release17
from run17 import WORK,RESULTS,read_json,save
from paths17 import TRIPS

PARENT={'C16':'C17','CX':'X17','tripC':'trip17','returnC':'return17',
        'minC':'play17','minCX':'minX17','proofC':'proof17','proofCX':'verifyX','idC':'id17'}
TIMED=rollup16.TIMED+('terrain','regions')
PROOF=('proof','witness')
ORACLE=TIMED+PROOF
GROUPS=ORACLE+('memory','optical','ablate','depth','stills','film','trace')
SPLIT=['speed20-q1','speed40-q1','dense-q1','walkway-q1','soar-q1','pressure']
SCENERY=('shadow','edgeSun','face','plane','gully','hollow','snow','ravine')
SEQUENCES=('shadow','edgeSun','hollow','snow')

def medium(a):
    if a in PARENT or a=='control17':return 'base'
    return release17.MODES.get(a,'candidate')

def group(g):
    if g in rollup16.TIMED+('memory','proof','depth','film'):
        for i,(_,a,l) in enumerate(rollup16.plan((g,))):
            if a not in PARENT:continue
            yield from ((a,l),(PARENT[a],l))[::1 if i%2==0 else -1]
    elif g=='terrain':
        for a,l in [('C16','start-case_10_1_3'),('C16','pressure_10_1_3'),
                    ('CX','dense-q1_10_1_0'),('CX','walkway-q1_10_1_0'),
                    ('CX','soar-q1_10_1_0'),('CX','land-q1_10_1_0'),
                    ('CX','highorbit-q1_10_1_0'),('CX','highbank-q1_10_1_0'),
                    ('C16','revisit_10_1_0'),('C16','nw-20-q1_10_1_3')]:
            yield a,l
            yield PARENT[a],l
    elif g=='regions':
        for t in TRIPS:
            for a in ('light17','control17'):yield a,t['name']+'-q1_10_1_3'
    elif g=='witness':
        for name in SCENERY+('shale','crest','green','rocky','plain','steppe'):
            yield 'verifyLight',name+'-w_10_1_3'
        for a in ('proofC','proof17'):
            yield a,'revisit-w_10_1_3'
        for a in ('proofCX','verifyX'):
            for name in ('shuttle','swivel','rock','bob'):yield a,name+'-w_10_1_3'
    elif g=='optical':
        for a in ('minC','play17'):
            for name in ('start','relocate','pressure','speed20','speed40','nw-40'):
                yield a,name+'-mem_10_1_0'
    elif g=='ablate':
        for a in ('flat17','raw17','local17','sun17'):
            for case in SPLIT:
                for p in (0,3):yield a,case+'_10_1_'+str(p)
    elif g=='stills':
        for t in TRIPS:
            name=t['name']
            for a in ('control17','light17','local17','sun17','raw17','flat17'):
                if name not in SCENERY and a not in ('control17','light17','flat17'):continue
                yield a,name+'-sun_10_1_3_1030'
        for name in ('swivel','bob','rock','home','valley'):
            for a in ('CX','X17'):yield a,name+'-compare_10_1_3_1012'
    elif g=='trace':
        for a in ('trace17','returnC'):yield a,'long40-east_10_1_3_1064'
        for a in ('C16','C17'):yield a,'revisit-film_10_1_3_1006'
    elif g=='flyby':
        for name in SEQUENCES:
            for a in ('control17','light17'):yield a,name+'-film_10_1_3_1003'
        for a in ('CX','X17'):yield a,'swivel-film_10_1_3_1003'
    else:raise KeyError(g)

def plan(groups):
    jobs=[(g,a,l) for g in groups for a,l in group(g)]
    duplicate=[k for k,v in Counter((a,l) for g,a,l in jobs).items() if v>1]
    assert not duplicate,duplicate
    return jobs

def ready(a,l):
    root=RESULTS/a/l
    if not all((root/n).is_file() for n in ('run.json','summary.json','host.json')):return False
    b=read_json(root.parent/'build.json')
    if b['logger'] in (1,2):
        if not (RESULTS/'stats16'/a/(l+'.json')).is_file():return False
        if not all((root/n).is_file() for n in ('H6.bin.gz','H16.bin.gz')):return False
    if b['validation']:
        if not (root/'H6.xyz.gz').is_file():return False
        if b.get('mip17') and not (root/'H17.bin.gz').is_file():return False
    if int(read_json(root/'run.json')['config'].split()[-1]):
        if not (WORK/'runs'/a/l/'elf/H6.gs').stat().st_size:return False
    return True

def execute(groups):
    jobs=plan(groups)
    for i,(g,a,l) in enumerate(jobs):
        if ready(a,l):continue
        if (WORK/'hold17').is_file():
            raise SystemExit('Qualification held before '+g+' '+a+' '+l)
        print(f'{i+1}/{len(jobs)}',g,a,l,flush=True)
        run17.job(medium(a),a,l)
        assert ready(a,l),(a,l)
    print('Complete',groups,len(jobs),flush=True)

if __name__=='__main__':
    args=sys.argv[1:] or list(GROUPS)+['flyby']
    if args[0]=='plan':
        tasks=plan(args[1:] or list(GROUPS)+['flyby'])
        save(RESULTS/'matrix17.json',tasks)
        print(Counter(g for g,a,l in tasks))
    else:execute(args)
