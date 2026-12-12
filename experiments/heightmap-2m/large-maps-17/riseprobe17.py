"""Small optical screen of the upward transfer hypothesis. Separate from qualification."""
from pathlib import Path
import sys
import shutil
import numpy as np
from matrix17 import RESULTS, WORK, save, read_json, ready, run17
from build17 import HERE, build, metadata, sha
from cost17 import check_one, aggregate, sc, at
from aligned17 import offsets
from pressure17 import WINDOW, equivalent, exposure
import retry17
import rise17
import shadeproof17

NAMES={'C17':('C17',False,0),'X17':('X17',False,0),
       'riseNW':('C17',True,0),'riseX':('X17',True,0),'risePlay':('play17',True,0),
       'riseCheck':('proof17',True,0),'directionA':('C17',False,1),'directionB':('C17',True,1)}
PAIRS=[('C17','riseNW',s+'_10_1_'+str(p))
       for p in (0,3) for s in ('nw-40-q1','nw-20-q1','speed40-q1')]
PAIRS+=[('X17','riseX','highorbit-q1_10_1_0'),('X17','riseX','dense-q1_10_1_3')]


def manifest():
    p=HERE/'results/release-b.json'
    return read_json(p if p.exists() else HERE/'results/release.json')


OPTIONS={'--growth':('growth','move','directionC',rise17.growth),
         '--inline':('inline','fold','directionD',rise17.inline_growth)}
import ticket17
OPTIONS['--indexed']=('indexed','list','directionE',ticket17.overlay)
active=[v for flag,v in OPTIONS.items() if flag in sys.argv]
assert len(active)<=1
LABEL,PREFIX,WINDOW_ARM,transform=active[0] if active else ('rise','rise','directionB',rise17.overlay)
if active:
    def alternate(key):
        return key.replace('rise',PREFIX).replace('directionB',WINDOW_ARM)
    NAMES={alternate(k):v for k,v in NAMES.items()}
    PAIRS=[(a,alternate(b),l) for a,b,l in PAIRS]


def prepare(qualified):
    release=manifest()
    metadata()
    assert WORK.resolve()!=qualified.resolve()
    for name in ('candidate.iso','candidate.json'):
        dst=WORK/name
        if not dst.exists():shutil.copyfile(qualified/name,dst)
        assert sha(qualified/name)==sha(dst)
    assert sha(WORK/'candidate.iso')==release['discs']['candidate']['sha256']
    control=retry17.overlay
    def trial(units,change):
        control(units,change)
        transform(units,change)
    for name,(arm,variant,capture) in NAMES.items():
        spec=release['programs'][arm]
        p=list(spec['parameters'])
        assert p[-1]=='brief+retry'
        p[0]=name
        try:
            if variant:retry17.overlay=trial
            if not (WORK/'builds'/name/'build.json').is_file():build(*p,str(capture))
        finally:
            retry17.overlay=control
        if name==arm:assert sha(WORK/'builds'/arm/'H6.elf')==spec['elf']['sha256']
        assert read_json(RESULTS/name/'build.json')['material17']==read_json(qualified/'results'/arm/'build.json')['material17']


def check(arm,l):
    if not ready(arm,l):run17.job('candidate',arm,l)
    assert ready(arm,l)


def pixels():
    test=WINDOW_ARM
    for a in ('directionA',test):check(a,WINDOW)
    x,p,im,t=exposure('directionA')
    y,q,jm,u=exposure(test)
    from reentry17 import FIRST,LIMIT
    delta=u-t
    frames=[]
    for k in range(max(FIRST,FIRST-delta),min(LIMIT,LIMIT-delta)):
        if not all(equivalent(x[j],y[j+delta]) and p[j]==q[j+delta] for j in (k-1,k)):continue
        d=np.abs(im[k-FIRST].astype('i2')-jm[k-FIRST+delta].astype('i2'))
        frames.append(dict(k=k,pixels=int(np.count_nonzero(d.any(axis=-1))),maxDelta=int(d.max()),
                           pressure=bool(x[k]['pressure']),sustained=bool(x[k]['pressure'] and x[k-1]['pressure'])))
    r=dict(offset=delta,aligned=len(frames),change=sum(f['pixels'] for f in frames),
           sustained=sum(f['sustained'] for f in frames))
    print('GS',r,flush=True)
    save(RESULTS/'tables'/(LABEL+'Pixels.json'),dict(**r,frames=frames))
    assert len(frames)>=480 and r['sustained'] and not r['change']


def validate():
    label='nw-40-w_10_1_3'
    verify=PREFIX+'Check'
    check(verify,label)
    s=shadeproof17.inspect(verify,label)
    assert len(s['frames'])>300 and all(not(q['badColors'] or q['badUV'] or q['badSeams']) for q in s['frames'])
    check(PREFIX+'Play','nw-40-mem_10_1_3')


def samples():
    for i,(a,b,l) in enumerate(PAIRS):
        for arm in (a,b)[::(1 if i%2==0 else -1)]:
            check(arm,l)


def costs(partial=False):
    rec={}
    for a,b,l in PAIRS:
        if partial and not all(ready(arm,l) for arm in (a,b)):continue
        old,new=[check_one(arm,l) for arm in (a,b)]
        for attr in ('config','profile','application','firmware','disc'):
            assert old[attr]==new[attr]
        x,y,exact,bounded,meta=offsets(a,b,l)
        pressure=x[:,sc('pressure')]>0
        repeat=pressure&np.r_[False,pressure[:-1]]
        row=dict(match=meta)
        row['all']={}
        for arm,key in ((a,'before'),(b,'after')):
            r=at(arm,l)[0]
            row['all'][key]=aggregate(r[r[:,1]==2])
        for k,mask in [('exact',exact),('pressure',exact&pressure),('sustained',exact&repeat),
                       ('other',exact&~repeat),('onset',exact&pressure&~repeat)]:
            if mask.any():row[k]=dict(before=aggregate(x[mask]),after=aggregate(y[mask]))
        rec[l]=row
        for k in ('all','exact','sustained'):
            if k not in row:continue
            print(l,k,row[k]['before']['n'],*[round(row[k][s][f],4)
                  for f in ('mean','packMean','p99','over10','late','lost') for s in ('before','after')],flush=True)
    if not partial:save(RESULTS/'tables'/(LABEL+'Cost.json'),rec)


if __name__=='__main__':
    source=Path(sys.argv[1]).resolve()
    for task in sys.argv[2:]:
        if task in OPTIONS:continue
        if task=='prepare':prepare(source)
        elif task=='partial':costs(True)
        else:dict(validate=validate,pixels=pixels,samples=samples,costs=costs)[task]()
