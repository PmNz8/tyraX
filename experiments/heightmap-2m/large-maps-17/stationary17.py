"""Check stationary GS repeatability during the scripted hold, before any move."""
from collections import Counter
import numpy as np
from visual17 import sources, frame, equivalent, RESULTS, read_json, save

SIDES = ('C16b','C17')
CAMERA = 'x z eye h pitch yaw px pz heading'.split()


def inspect(label, info):
    data = sources([info['sources'][k]['arm'] for k in SIDES],label)
    for side in SIDES:
        assert data[side]['hash']==info['sources'][side]['sha256']
    a,b = (data[key] for key in SIDES)
    ticks = sorted(k for k in set(a['ticks']) & set(b['ticks']) if 0<k<150)
    y,x = np.indices((448,448))
    # Fixed before looking at any images. The same border as the return test.
    # Includes sky and any objects in the border. No threshold on pixel change.
    edge = (x<50)|(x>=398)|(y<100)
    rejected = Counter()
    pairs = []
    for first,last in zip(ticks,ticks[1:]):
        steps = range(first-1,last+1)
        if any(case['rows'][k]['screen']&1 for case in (a,b) for k in steps):
            rejected['panel']+=1
            continue
        if any(any(case['rows'][k][col]!=a['rows'][first][col] for col in CAMERA)
               or case['rows'][k]['moved'] for case in (a,b) for k in steps):
            rejected['camera']+=1
            continue
        # The dragon can animate across time, but the two guests must have the
        # same pose, actual and planned cuts and object levels at each step.
        if any(not equivalent(a['rows'][k],b['rows'][k]) or a['towns'][k]!=b['towns'][k]
               for k in steps):
            rejected['guestMismatch']+=1
            continue
        def unchanged(case,k):
            r,base=case['rows'][k],case['rows'][first]
            return (all(r[key]==base[key] for key in ('tri','pressure','kept','n')) and
                    np.array_equal(r['active'],base['active']) and np.array_equal(r['plan'],base['plan'])
                    and case['towns'][k]==case['towns'][first])
        locked=all(unchanged(case,k) for k in steps for case in (a,b))
        row=dict(first=first,last=last,locked=locked)
        before=[]
        for side in SIDES:
            start=frame(data,side,first)[:,:,:3].astype('i2')
            before.append(start)
            end=frame(data,side,last)[:,:,:3].astype('i2')
            delta=np.max(np.abs(start-end),axis=2)
            row[side]=dict(different=int((delta[edge]>0).sum()),maximum=int(delta[edge].max()),
                           over4=int((delta[edge]>4).sum()),inside=int((delta[~edge]>0).sum()))
        row['differentBetweenBuilds']=int(np.any(before[0]!=before[1],axis=2)[edge].sum())
        pairs.append(row)
    assert len(pairs)+sum(rejected.values())==max(len(ticks)-1,0)
    return dict(borderPixels=int(edge.sum()),pairs=pairs,rejected=dict(rejected))


def audit():
    scenes={}
    for file in sorted((RESULTS/'visual17/stills').glob('*.json')):
        info=read_json(file)
        scenes[file.stem]=inspect(info['label'],info)
    assert len(scenes)==19
    summary={}
    for locked,name in ((True,'fixedCut'),(False,'changingCut')):
        rows=[(label,p) for label,scene in scenes.items() for p in scene['pairs'] if p['locked']==locked]
        total=dict(scenes=len({label for label,p in rows}),pairs=len(rows),
                   border=sum(scenes[label]['borderPixels'] for label,p in rows),
                   differentBetweenBuilds=sum(p['differentBetweenBuilds'] for _,p in rows))
        for side in SIDES:
            total[side]={k:sum(p[side][k] for _,p in rows) for k in ('different','over4','inside')}
            total[side]['maximum']=max((p[side]['maximum'] for _,p in rows),default=0)
        summary[name]=total
        print(name,total)
    save(RESULTS/'tables/stationary17.json',dict(summary=summary,scenes=scenes,
        scope='Adjacent exposures before step 150 with a stationary camera. Border includes sky. The centre includes the animated dragon.'))


if __name__=='__main__':
    audit()
