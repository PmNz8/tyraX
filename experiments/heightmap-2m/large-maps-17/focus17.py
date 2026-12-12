"""View three corner transitions with the final texture and the old renderer.

The only source edit to the region-enabled matched controls gates the GS dump
by update number. These are isolated illustration jobs outside the timing set.
"""
from pathlib import Path
import hashlib
import shutil
import sys
import numpy as np
from matrix17 import RESULTS, WORK, read_json, ready, run17, save
from release17 import parameters
from build17 import HERE, BASE, build, metadata, sha
from seal17 import signature
from visual17 import q, read, replay, frames, companion, project, sample, put, encode, equivalent
from stability17 import Y
from rollup16 import series
import reentry17


CASES = {
    # Two largest southwest differences on the independently observed
    # baked surface and the two earlier northwest screening sites.
    'SW': (2120,2360,[(776.2044001059148,29524.947633358854),
                     (1909.2265635165456,29511.853890680046)]),
    'NW': (2620,3120,[(413.53,536.77),(665.97,1082.90)]),
    # Only the ground is drawn in this pair. The near point falls inside
    # the conservative rider exclusion around the centre of the image.
    'NE': (2120,2360,[(32642.157224755254,13.903682634475679)])
}
ARMS = (('control17','C16b','base'), ('light17','C17','candidate'))


def label(case):
    part='0' if case=='NE' else '3'
    return case.lower()+'-40-focus_10_1_'+part+'_1001'


def executable(case,side):
    return ('SW' if case=='NE' else case)+side


def verify_source(arm, original, first, limit, manifest, gate=None):
    compiled = WORK/'build'/arm
    b = read_json(RESULTS/arm/'build.json')
    expected = manifest['programs'][original]
    assert b['window17']==(2 if gate else 1) and b['input']==expected['input']
    assert b['material17']==expected['texture']==sha(compiled/'material.bin')
    assert b['elf']==sha(WORK/'builds'/arm/'H6.elf')
    files = {f:sha(compiled/'src'/f) for f in b['source']}
    assert files==b['source']
    raw = (compiled/'src/game.cpp').read_bytes()
    predicate = gate or f'k>={first}&&k<{limit}'
    prefix = f'if(capture&&{predicate}&&'.encode()
    assert raw.count(prefix)==1
    restored = raw.replace(prefix,b'if(capture&&')
    files['game.cpp']=hashlib.sha256(restored).hexdigest()
    assert signature(files)==expected['source'],arm
    return dict(arm=arm, elf=b['elf'], original=original, restoredSource=signature(files),
                window=[first,limit], texture=b['material17'])


def prepare(prior):
    manifest=read_json(HERE/'results/release.json')
    assert WORK.resolve()!=prior.resolve() and WORK.name=='focus17'
    metadata()
    for name in ('candidate.iso','candidate.json'):
        dest=WORK/name
        if not dest.exists():
            shutil.copyfile(prior/name,dest)
    assert sha(WORK/'candidate.iso')==manifest['discs']['candidate']['sha256']
    assert sha(BASE/'candidate.iso')==manifest['base']['disc']['sha256']
    checks={}
    for case,(first,limit,_) in CASES.items():
        if case=='NE':
            assert CASES['SW'][:2]==(first,limit)
            continue
        reentry17.FIRST, reentry17.LIMIT = first,limit
        for parent,side,_ in ARMS:
            arm=case+side
            if not (WORK/'builds'/arm/'build.json').is_file():
                args=list(parameters(parent))
                args[0]=arm
                build(*args,window='1')
            checks[arm]=verify_source(arm,parent,first,limit,manifest)
            print('Source',case,side,checks[arm]['restoredSource'],flush=True)
    save(RESULTS/'tables/focus-source.json',checks)


def acquire():
    for case in CASES:
        for _,side,disc in ARMS:
            arm=executable(case,side)
            name=label(case)
            if not ready(arm,name):
                run17.job(disc,arm,name)
            assert ready(arm,name)


def view(case,side):
    name=label(case)
    p=RESULTS/executable(case,side)/name
    rows=read(p)[2]
    towns=companion(p,rows,True)['history'] if case!='NE' else [None]*len(rows)
    pics=frames(executable(case,side),name)
    first,limit,_=CASES[case]
    assert len(pics)==limit-first
    origin=next(r['k'] for r in rows if r['moved'] and not (r['screen']&1))
    return rows,towns,pics,origin


def visible(sim,r,x,z):
    q.rebuild(sim,r,None)
    try:
        floor=float(sample(sim.draw,x,z)[0])
    except AssertionError:
        return
    u,v,d=project(r,x,z,floor)
    i,j=int(round(224+u)),int(round(224-v))
    if not (8<i<440 and 8<j<440 and d>8):
        return
    if r['parts'] and abs(i-224)<146 and 131<j<435:
        return
    if r['submitted']:
        return
    t=np.linspace(.005,.998,900)
    try:
        floors=sample(sim.draw,r['x']+(x-r['x'])*t,r['z']+(z-r['z'])*t)
    except AssertionError:
        return
    margin=float(np.min(r['eye']+(floor-r['eye'])*t-floors))
    if margin<-.01:
        return
    s=sim.draw
    mask=(s[:,0]<=x)&(s[:,1]<=z)&(s[:,0]+4*s[:,2]>x)&(s[:,1]+4*s[:,2]>z)
    assert mask.sum()==1
    return dict(col=i,row=j,step=int(s[mask,2][0]),floor=floor,depth=float(d),margin=margin)


def anchor(case,raw,ref):
    if case!='NE':
        return equivalent(raw,ref)
    # The independent timing trace contains the actor. Compare only the
    # camera, feet XZ and actual terrain inputs in the terrain-only pair.
    keys='x z eye h pitch yaw px pz tri n pressure kept moved'.split()
    return (all(raw[t]==ref[t] for t in keys) and np.array_equal(raw['plan'],ref['plan'])
            and sorted(raw['active'].tolist())==sorted(ref['active'].tolist()))


def compare(case,prior):
    first,limit,targets=CASES[case]
    a,ha,fa,oa=view(case,'C16b')
    b,hb,fb,ob=view(case,'C17')
    nominal=prior/'results/C17'/(case.lower()+'-40-q1_10_1_3')
    ref=read(nominal)[2]
    ref_origin=next(r['k'] for r in ref if r['moved'] and not r['screen']&1)
    shift=oa-ob
    offset=ref_origin-ob
    spans=[]
    synced={}
    for k in range(max(first,first-shift),min(limit,limit-shift)):
        if not all(equivalent(a[j+shift],b[j]) and ha[j+shift]==hb[j] and
                   not ((a[j+shift]['screen']|b[j]['screen'])&1) for j in (k-1,k)):
            continue
        if not spans or k!=spans[-1][-1]+1:
            spans.append([])
        spans[-1].append(k)
        synced[k]=all(anchor(case,b[j],ref[j+offset]) for j in (k-1,k))
    longest=max(spans,key=len)
    assert len(longest)>=20
    i,j=longest[0]-first,longest[-1]+1-first
    out=WORK/'media17'
    path='filmy/'+case+'-final.mp4'
    movie=encode([fa[i+shift:j+shift],fb[i:j]],0,j-i,1,out/path)
    result=dict(name=case,groundOnly=case=='NE',shift=shift,refOffset=offset,interval=[first,limit],
                matched=len(synced),alsoTimed=sum(synced.values()),spans=[[v[0],v[-1]] for v in spans],
                start=longest[0],end=longest[-1],stride=1,movie=movie,path=path,
                seconds=len(longest)*1001/60000,targets=[])
    sim=replay()
    for index,(x,z) in enumerate(targets):
        points=[]
        for k,matched in synced.items():
            pos=visible(sim,b[k],x,z)
            if not pos:
                continue
            u,v=pos['col'],pos['row']
            rec=dict(k=k,baseK=k+shift,refK=k+offset,timed=matched,**pos)
            for tag,pic in [('C16b',fa[k+shift-first]),('C17',fb[k-first])]:
                for size in (1,3,5):
                    w=size//2
                    rec[tag+str(size)]=float((pic[v-w:v+w+1,u-w:u+w+1,:3]@Y).mean())
            points.append(rec)
        if points:
            series(RESULTS/'tables'/(case+str(index)+'.csv'),points)
        pairs=[(p,r) for p,r in zip(points,points[1:]) if r['k']==p['k']+1]
        record=dict(x=x,z=z,kept=len(points),pairs=len(pairs))
        for test,subset in [('all',pairs),('lod',[(p,r) for p,r in pairs if p['step']!=r['step']])]:
            record[test]=dict(n=len(subset))
            for arm in ('C16b','C17'):
                for size in (1,3,5):
                    key=arm+str(size)
                    diff=[abs(r[key]-p[key]) for p,r in subset]
                    if diff:
                        record[test][key]=dict(mean=float(np.mean(diff)),peak=max(diff),over8=sum(v>8 for v in diff))
        if case in ('SW','NE'):
            # Sites chosen from the motion replay before optical readback.
            expected=2251+index if case=='SW' else 2155
            event=next(((p,r) for p,r in pairs if r['refK']==expected),None)
            record['expected']=expected
            record['event']=event
            if event:
                record['photos']=[]
                for rr in event:
                    k=rr['k']
                    record['photos'].append({side:put(pic[ii],out/'kadry'/case/(str(k)+'-'+side+'.png'))
                           for side,pic,ii in [('C16b',fa,k+shift-first),('C17',fb,k-first)]})
        result['targets'].append(record)
        print(case,index,'matched',len(synced),'timed',result['alsoTimed'],'visible',len(points),
              'events',record.get('event') is not None,record['lod'].get('C175'),flush=True)
    save(RESULTS/'tables'/(case+'-final.json'),result)


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    for stage in sys.argv[2:] or ['prepare','acquire','measure']:
        if stage=='prepare':
            prepare(root)
        elif stage=='acquire':
            acquire()
        elif stage=='measure':
            for name in CASES:
                compare(name,root)
        else:
            raise ValueError(stage)
