"""Check the actual GS image before and after the camera revisits a location.

Compare each build with itself across time. Keep all eligible pairs.
The fixed outer strips never depend on the
size or position of an observed difference.
"""
import sys
import numpy as np
import run17
from matrix17 import ready, medium, read_json
from trace17 import verify
from visual17 import sources, frame, put, OUT, RESULTS, save, REPHOTO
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
    if title in ('revisit','settlement'):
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
            same_sample = all(rows[first-d][key]==rows[last-d][key] for d in (0,1) for key in ('clip','sample'))
            # C16 and C17 omit the optional pose CRC. The base keyframe
            # alone says nothing about interpolation between two samples.
            same_phase = same_sample and all(rows[first-d]['phase']==rows[last-d]['phase'] for d in (0,1))
            change = np.abs(frame(data,side,first)[:,:,:3].astype(int)-frame(data,side,last)[:,:,:3])
            visible = np.max(change,axis=2)
            bounds = visible[outer]
            pairs.append(dict(first=first,last=last,cut=identical,samePhase=same_phase,sameSample=same_sample,
                phases=[a['phase'],b['phase']],
                differentSites=different_sites(case,first,last),
                slots=[a['resident'],b['resident']],eyes=[a['eye'],b['eye']],triangles=a['tri'],
                different=int((visible>0).sum()),outerDifferent=int((bounds>0).sum()),
                outerOver4=int((bounds>4).sum()),outerMax=int(bounds.max()),
                outerMean=float(change[outer].mean())))
    record=dict(arm=case['arm'],before=pre,after=post,pairs=pairs,outerPixels=int(outer.sum()))
    if not pairs:
        print(title,side,'no matching stationary pair',pre,post,flush=True)
        return record
    # Prefer the same cut, buildings, phase and base sample, then chronological
    # order. Never rank by pixel difference. The numbers include all pairs.
    chosen = min(pairs,key=lambda p:(p['cut']!=True,bool(p['differentSites']),
                                     not p['samePhase'],not p['sameSample'],p['first'],p['last']))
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
        samePhase=sum(p['samePhase'] for p in pairs),
        sameSample=sum(p['sameSample'] for p in pairs),
        cutTownAndPhase=sum(not p['differentSites'] and p['samePhase'] and p['cut']==True for p in pairs),
        largestDifferencePixels=max(p['different'] for p in pairs),
        allSame=sum(p['different']==0 for p in pairs),
        outerSame=sum(p['outerDifferent']==0 for p in pairs),
        mostOuterOver4=max(p['outerOver4'] for p in pairs),
        highestOuterDelta=max(p['outerMax'] for p in pairs))
    record['statistics']=stats
    print(title,side,stats,'selected',chosen['first'],chosen['last'],flush=True)
    return record


ISOLATED = 'long40-east_10_1_0_1064'
SETTLEMENT = 'rephoto-film_10_1_2_1006'


def supplement():
    # Keep extra diagnostic captures out of the frozen timing matrix.
    # No rider, houses or lighting witnesses are needed to see the ground.
    for arm in ('returnC','trace17'):
        if not ready(arm,ISOLATED):
            run17.job(medium(arm),arm,ISOLATED)
        assert ready(arm,ISOLATED)
    verify(0)
    # The legacy route 28 parser silently disabled its two film captures.
    # Preserve both original jobs and add the same optical route with stride 6.
    for arm in ('C16','C17'):
        for label in (REPHOTO,SETTLEMENT):
            if not ready(arm,label):
                run17.job(medium(arm),arm,label)
            assert ready(arm,label)


def cross_check(output):
    # The static control differs only in the actor bit. Compare the real
    # camera, capped surface and building history, including the previous
    # update. Keep unmatched cases explicit. Never infer a pose from a sample.
    full=sources(['C16','C17'],REPHOTO)
    town=sources(['C16','C17'],SETTLEMENT)
    for side in ('C16b','C17'):
        u,v=full[side],town[side]
        assert u['ticks']==v['ticks']
        source=RESULTS/u['arm']
        a,b=[read_json(source/label/'run.json') for label in (REPHOTO,SETTLEMENT)]
        assert b['config']=='28 7168 1 1140 0 0 1 2 10 1006'
        assert all(a[k]==b[k] for k in ('disc','elf','profile','application','bios','speed','gs'))
        fields='x z eye h pitch yaw n tri kept pressure n0 n1 n2 submitted decor'.split()
        def valid(k):
            for i in (k-1,k):
                a,b=u['rows'][i],v['rows'][i]
                assert a['parts']==3 and b['parts']==2
                if a['screen']&1 or b['screen']&1:return False
                if any(a[f]!=b[f] for f in fields):return False
                if sorted(a['active'].tolist())!=sorted(b['active'].tolist()):return False
                if not np.array_equal(a['plan'],b['plan']):return False
                if u['towns'][i]!=v['towns'][i]:return False
            return True
        static={(p['first'],p['last']):p for p in output['settlement'][side]['pairs']}
        repeated=output['revisit'][side]
        valid_ticks={k for k in repeated['before']+repeated['after'] if valid(k)}
        selected=[]
        for p in repeated['pairs']:
            pair=(p['first'],p['last'])
            if pair in static and all(k in valid_ticks for k in pair):
                p['withoutActor']=static[pair]['different']
                selected.append(p)
        repeated['withoutActor']=dict(both=len(selected),
            same=sum(p['withoutActor']==0 for p in selected),
            changedWithActor=sum(p['different']>0 for p in selected),
            maxDifferent=max((p['withoutActor'] for p in selected),default=None))
        print(side,'without actor',repeated['withoutActor'],flush=True)


def run():
    output={}
    for title,arms,label in (
        ('revisit',['C16','C17'],REPHOTO),
        ('settlement',['C16','C17'],SETTLEMENT),
        ('eviction',['returnC','trace17'],'long40-east_10_1_3_1064'),
        ('terrain',['returnC','trace17'],ISOLATED)):
        data=sources(arms,label)
        output[title]={side:inspect(data,side,title) for side in ('C16b','C17')}
        del data
    for name in ('revisit','settlement'):
        assert all(v['pairs'] and v['statistics']['comparableCuts'] for v in output[name].values())
    cross_check(output)
    assert all(v['pairs'] and v['evictedAndReadKeys'] for v in output['terrain'].values())
    save(RESULTS/'tables/reappearance17.json',output)


if __name__=='__main__':
    if '--supplement' in sys.argv:
        supplement()
    else:
        run()
