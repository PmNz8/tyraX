"""Check the actual GS image before and after the camera revisits a location.

This compares a build with itself across time, separately from the C16b and C17 comparisons
pairing. Keep all eligible pairs. The fixed outer strips never depend on the
size or position of an observed difference.
"""
import sys
import numpy as np
import run17
from matrix17 import ready, medium
from trace17 import verify
from visual17 import sources, frame, put, OUT, RESULTS, save
from lab16 import NONE

FIELDS = 'x z eye h pitch px pz actorY'.split()
ANGLES = ('yaw','heading')
COUNTS = 'n tri kept pressure'.split()


def compatible(data, first, last):
    rows = data['rows']
    for previous in (0,1):
        a,b = rows[first-previous],rows[last-previous]
        if a['screen']&1 or b['screen']&1:
            return False
        if any(abs(a[k]-b[k])>1e-5 for k in FIELDS):
            return False
        if any(abs((a[k]-b[k]+180)%360-180)>1e-5 for k in ANGLES):
            return False
        if any(a[k]!=b[k] for k in COUNTS):
            return False

    return True


def cut(data, first, last):
    for previous in (0,1):
        a,b = (data['rows'][k-previous] for k in (first,last))
        if not all('active' in r and 'plan' in r for r in (a,b)):
            return None
        if sorted(a['active'].tolist())!=sorted(b['active'].tolist()) or not np.array_equal(a['plan'],b['plan']):
            return False
    return True


def different_sites(case, first, last):
    # The town's LOD hysteresis can depend on the inbound direction.
    changes = set()
    if case['towns']:
        for d in (0,1):
            a,b = (case['towns'][k-d] for k in (first,last))
            changes.update(j for j in a.keys()|b.keys() if a.get(j)!=b.get(j))
    return sorted(changes)


def inspect(data, side, title):
    case = data[side]
    rows = case['rows']
    ticks = [k for k in case['ticks'] if k>1 and not (rows[k]['screen']&1)]
    if title=='revisit':
        # The four relocations start at 220, 440, 660 and 880.
        pre = [k for k in ticks if 150<=k<220]
        post = [k for k in ticks if k>=960]
    else:
        pre = [k for k in ticks if rows[k]['legs']==0 and abs(rows[k]['px']-32608)<.01]
        post = [k for k in ticks if rows[k]['legs']>=1 and abs(rows[k]['px']-32608)<.01]
    yy,xx=np.indices((448,448))
    outer = (xx<50)|(xx>=398)|(yy<100)
    pairs=[]
    for first in pre:
        for last in post:
            if not compatible(case,first,last):
                continue
            identical = cut(case,first,last)
            a,b = rows[first],rows[last]
            same_pose = all(rows[first-d][key]==rows[last-d][key] for d in (0,1) for key in ('clip','sample'))
            change = np.abs(frame(data,side,first)[:,:,:3].astype(int)-frame(data,side,last)[:,:,:3])
            visible = np.max(change,axis=2)
            bounds = visible[outer]
            pairs.append(dict(first=first,last=last,cut=identical,samePose=same_pose,
                differentSites=different_sites(case,first,last),
                slots=[a['resident'],b['resident']],eyes=[a['eye'],b['eye']],triangles=a['tri'],
                different=int((visible>0).sum()),outerDifferent=int((bounds>0).sum()),
                outerOver4=int((bounds>4).sum()),outerMax=int(bounds.max()),
                outerMean=float(change[outer].mean())))
    record=dict(arm=case['arm'],before=pre,after=post,pairs=pairs,outerPixels=int(outer.sum()))
    if not pairs:
        print(title,side,'no matching stationary pair',pre,post,flush=True)
        return record
    # Prefer the same underlying cut and sampled animation, then chronological
    # order. Never rank by pixel difference. The numbers include all pairs.
    chosen = min(pairs,key=lambda p:(p['cut']!=True,bool(p['differentSites']),
                                     not p['samePose'],p['first'],p['last']))
    record['selected']=chosen
    record['pictures']={}
    record['views']={}
    for name in ('first','last'):
        k=chosen[name]
        r=rows[k]
        record['views'][name]={key:r[key] for key in ('k','x','z','eye','tri','n0','n1','n2','resident') if key in r}
        record['pictures'][name]=put(frame(data,side,k),OUT/'kadry'/('return-'+title)/f'{k:05}-{side}.png')
    window=rows[chosen['first']+1:chosen['last']+1]
    evicted,returned=set(),set()
    for r in window:
        if r['done'] in evicted:
            returned.add(r['done'])
        if r['evicted']!=NONE:
            evicted.add(r['evicted'])
    record['evictedKeys']=len(evicted)
    record['evictedAndReadKeys']=len(returned)
    stats=dict(n=len(pairs),comparableCuts=sum(p['cut']==True for p in pairs),
        sameTowns=sum(not p['differentSites'] for p in pairs),
        samePose=sum(p['samePose'] for p in pairs),
        fullMatches=sum(not p['differentSites'] and p['samePose'] and p['cut']==True for p in pairs),
        largestDifferencePixels=max(p['different'] for p in pairs),
        allSame=sum(p['different']==0 for p in pairs),
        outerSame=sum(p['outerDifferent']==0 for p in pairs),
        mostOuterOver4=max(p['outerOver4'] for p in pairs),
        highestOuterDelta=max(p['outerMax'] for p in pairs))
    record['statistics']=stats
    print(title,side,stats,'selected',chosen['first'],chosen['last'],flush=True)
    return record


ISOLATED = 'long40-east_10_1_0_1064'


def supplement():
    # Keep extra diagnostic captures out of the frozen timing matrix.
    # No rider, houses or lighting witnesses are needed to see the ground.
    for arm in ('returnC','trace17'):
        if not ready(arm,ISOLATED):
            run17.job(medium(arm),arm,ISOLATED)
        assert ready(arm,ISOLATED)
    verify(0)


def run():
    output={}
    for title,arms,label in (
        ('revisit',['C16','C17'],'revisit-film_10_1_3_1006'),
        ('eviction',['returnC','trace17'],'long40-east_10_1_3_1064'),
        ('terrain',['returnC','trace17'],ISOLATED)):
        data=sources(arms,label)
        output[title]={side:inspect(data,side,title) for side in ('C16b','C17')}
        del data
    assert all(v['pairs'] and v['statistics']['comparableCuts'] for v in output['revisit'].values())
    assert all(v['pairs'] and v['evictedAndReadKeys'] for v in output['terrain'].values())
    save(RESULTS/'tables/reappearance17.json',output)


if __name__=='__main__':
    if '--supplement' in sys.argv:
        supplement()
    else:
        run()
