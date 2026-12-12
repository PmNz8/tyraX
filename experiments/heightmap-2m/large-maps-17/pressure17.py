"""Narrow optical experiment prompted by the northwest pressure replay."""
from pathlib import Path
import sys
import numpy as np
from matrix17 import RESULTS,WORK,save,read_json,ready,run17
from visual17 import q,baseline,read,frames,companion,project,sample,put,encode,equivalent
from reentry17 import FIRST,LIMIT
from stability17 import Y
from appearance17 import dist
import shadeproof17
from cost17 import check_one,aggregate,sc
from aligned17 import offsets
from rollup16 import series

WINDOW='nw-40-focus_10_1_3_1001'
COMPARE=['pressure_10_1_3','speed40-focus_10_1_3','nw-40-focus_10_1_3','nw-40-focus_10_1_0']
BASE='C17'
BRIEF='--brief' in sys.argv
CURVE='brief' if BRIEF else 'slow'
TAG='Brief' if BRIEF else ''
NAME='NW'+TAG
ARM='bRamp' if BRIEF else 'rRamp'
WINA='winA'
WINB='winBrief' if BRIEF else 'winRamp'
PROOF='bCheck' if BRIEF else 'rBurst'
PLAY='bPlay' if BRIEF else 'rPlay'
SITE=(413.53,536.77)
# The frozen-world diagnostic found the 8/16 m switch on the approach.
# Use a fixed coordinate, not the brightest pixel from either capture.
def prepare():
    from build17 import HERE,metadata,build,master,sha
    # Recreate the first selected release as the paired pressure control.
    ref=HERE/'results/release-a.json'
    first=read_json(ref if ref.is_file() else HERE/'results/release.json')
    metadata()
    for arm in ('play17',BASE):
        spec=first['programs'][arm]
        if not (WORK/'builds'/arm/'build.json').exists():build(*spec['parameters'])
        assert sha(WORK/'builds'/arm/'H6.elf')==spec['elf']['sha256']
    if not (WORK/'candidate.iso').exists():master('play17','candidate')
    assert sha(WORK/'candidate.iso')==first['discs']['candidate']['sha256']
    for arm,parent,curve,window in (
        (ARM,'C16',CURVE,0),(PROOF,'proofC',CURVE,0),(PLAY,'minC',CURVE,0),
        (WINA,'C16','off',1),(WINB,'C16',CURVE,1)):
        if not (WORK/'builds'/arm/'build.json').exists():
            build(arm,parent,'full','fern','1','3','1','74','0','1','flight',curve,str(window))
        b=read_json(RESULTS/arm/'build.json')
        assert b['recovery17']==curve and b['window17']==window and b['parent17']==parent
        assert sha(WORK/'builds'/arm/'H6.elf')==b['elf']

def screen():
    jobs=[(PROOF,'pressure-w_10_1_0'),(ARM,COMPARE[0]),(ARM,COMPARE[1]),
          (WINA,WINDOW),(WINB,WINDOW),(PLAY,'pressure-mem_10_1_3'),
          (BASE,COMPARE[0]),(BASE,COMPARE[1]),(PROOF,'nw-40-w_10_1_3')]
    for label in COMPARE[2:]:jobs.extend([(BASE,label),(ARM,label)])
    for arm,label in jobs:
        if not ready(arm,label):run17.job('candidate',arm,label)
        if arm==PROOF:
            rec=shadeproof17.inspect(arm,label)
            assert len(rec['frames'])>300,(arm,label,'missing recovery samples')
            assert all(not (r['badSeams'] or r['badUV'] or r['badColors']) for r in rec['frames'])

def costs():
    records={}
    for l in COMPARE:
        for a in (BASE,ARM):check_one(a,l)
        x,y,exact,bounded,meta=offsets(BASE,ARM,l)
        records[l]=dict(meta=meta)
        for tag,test in [('active',bounded),('strict',exact),('pressure',bounded&(x[:,sc('pressure')]>0))]:
            if not test.any():continue
            groups=dict(before=aggregate(x[test]),after=aggregate(y[test]))
            records[l][tag]=groups
            print(l,tag,groups['before']['n'],*[round(groups[a][k],4) for k in ('mean','p99','peak') for a in groups],flush=True)
    save(RESULTS/('tables/pressureCost'+TAG+'.json'),records)

def exposure(arm):
    path=RESULTS/arm/WINDOW
    m,_,rows=read(path)
    side=companion(path,rows,True)
    photos=frames(arm,WINDOW)
    assert len(photos)==LIMIT-FIRST
    origin=next(int(r['k']) for r in rows if r['moved'] and not r['screen']&1)
    return rows,side['history'],photos,origin

def observe(site=SITE,postfix=''):
    a,ha,fa,oa=exposure(WINA)
    b,hb,fb,ob=exposure(WINB)
    sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
    x,z=site
    shift=ob-oa
    spans=[]
    points=[]
    for k in range(max(FIRST,FIRST-shift),min(LIMIT,LIMIT-shift)):
        k2=k+shift
        if not all(equivalent(a[j],b[j+shift]) and ha[j]==hb[j+shift] for j in (k-1,k)):continue
        if not spans or k!=spans[-1][-1]+1:spans.append([])
        spans[-1].append(k)
        r=a[k]
        q.rebuild(sim,r,None)
        y=float(sample(sim.draw,x,z)[0])
        u,v,d=project(r,x,z,y)
        i,j=int(round(224+u)),int(round(224-v))
        if not (8<i<440 and 8<j<440 and d>8):continue
        if abs(i-224)<146 and 131<j<435:continue
        t=np.linspace(.01,.998,500)
        floors=sample(sim.draw,r['x']+(x-r['x'])*t,r['z']+(z-r['z'])*t)
        margin=float(np.min(r['eye']+(y-r['eye'])*t-floors))
        if margin<-.01:continue
        s=sim.draw
        tile=(s[:,0]<=x)&(s[:,1]<=z)&(s[:,0]+4*s[:,2]>x)&(s[:,1]+4*s[:,2]>z)
        assert tile.sum()==1
        patch=lambda f,n:float(np.mean(f[n-FIRST,j-2:j+3,i-2:i+3,:3]@Y))
        points.append(dict(k=k,other=k2,column=i,row=j,step=int(s[tile,2][0]),y=y,clearance=margin,
                           before=patch(fa,k),after=patch(fb,k2),tri=r['tri'],pressure=r['pressure']))
    assert points and spans
    seq=max(spans,key=len)
    lo,hi=seq[0]-FIRST,seq[-1]-FIRST+1
    out=WORK/'media17'
    movie=encode([fa[lo:hi],fb[lo+shift:hi+shift]],0,hi-lo,1,out/'filmy'/(NAME+'.mp4')) if not postfix else None
    pairs=[(p,r) for p,r in zip(points,points[1:]) if r['k']==p['k']+1]
    result=dict(first=seq[0],last=seq[-1],origin=[oa,ob],shift=shift,location=site,movie=movie,
                contiguous=[len(s) for s in spans],frames=len(points),path='filmy/'+NAME+'.mp4')
    for test,pick in [('all',pairs),('lod',[(p,r) for p,r in pairs if r['step']!=p['step']]),
                      ('same',[(p,r) for p,r in pairs if r['step']==p['step']])]:
        if not pick:continue
        result[test]={}
        for key in ('before','after'):
            val=np.array([abs(p[key]-r[key]) for p,r in pick])
            result[test][key]=dict(**dist(val),over8=int((val>8).sum()),over16=int((val>16).sum()))
        print(test,len(pick),result[test],flush=True)
    pictures={}
    if pairs:
        worst=max(pairs,key=lambda q:abs(q[0]['before']-q[1]['before']))
        for rec in worst if not postfix else []:
            k=rec['k']
            pictures[k]={role:put(f[n-FIRST],out/'kadry'/NAME/f'{k:04}-{role}.png')
                         for role,f,n in [('before',fa,k),('after',fb,k+shift)]}
        result.update(worst=worst,pictures=pictures)
    series(RESULTS/('tables/pressureProbe'+TAG+postfix+'.csv'),points)
    save(RESULTS/('tables/pressureProbe'+TAG+postfix+'.json'),result)
    print('Window',WINDOW,'offset',shift,'longest',len(seq),flush=True)

def pictures():
    observe()
    observe((665.97,1082.90),'Far')

if __name__=='__main__':
    args=[s for s in sys.argv[1:] if s!='--brief'] or ['screen','cost','images']
    for name in args:{'prepare':prepare,'screen':screen,'cost':costs,'images':pictures}[name]()
