"""Verify the village silhouettes in the real GS depth and clipping path."""
import sys
import numpy as np
from pixels16 import marker,sample
from visual17 import sources,matched,metadata,put,frame,OUT,SIDE
from matrix17 import plan,read_json,save,RESULTS,ready


def identity(name,k):
    obj=frame(name[0],name[1],k)
    y,x,ids=marker(obj)
    raster=np.zeros(obj.shape[:2],dtype='<u2')
    raster[y,x]=ids+1
    return raster


def compare(label,arm):
    name=label.split('-')[0]
    SIDE.update({'idC':'C16b',arm:'C17'})
    ids=sources(['idC',arm],label)
    keys=['C16b','C17']
    result={}
    for key in keys:
        case=ids[key]['arm']
        table=sample(case,label)
        result[key]={r['k']:r for r in table['frames']}
    ok,unmatched,panels=matched(ids)
    assert ok,(name,'no aligned marker poses')
    meta=dict(label=label,arms=['idC',arm],mismatchedUpdates=unmatched,panels=panels,comparisons=[])
    if name.startswith('far'):
        # Production shading is unchanged for these two independent captures.
        # Require identical animation, selection, LOD, active set and previous frame.
        scene=sources(['CX','X17'],label)
        ok2,_,_=matched({**scene,'oldID':ids['C16b'],'newID':ids['C17']})
        candidates=sorted(set(ok)&set(ok2))
        assert candidates,(name,'no aligned photometric comparison')
        k=candidates[-1]
        meta['scene']=dict(frame=metadata(scene,k),pictures={
            key:put(frame(scene,key,k),OUT/'kadry'/name/f'{k:04}-{key}.png') for key in keys})
    for k in ok:
        a,b=[result[key][k] for key in keys]
        ra,rb=[identity((ids,key),k) for key in keys]
        assert int((ra>0).sum())==a['pixels'] and int((rb>0).sum())==b['pixels']
        # Pixel equality is more restrictive than equal LOD/group counters.
        meta['comparisons'].append(dict(k=k,pixelDelta=int((ra!=rb).sum()),old=a['pixels'],new=b['pixels'],
            seenOld=a['seen'],seenNew=b['seen'],newByLOD=b['visibleByLOD'],
            market=[row['groups'].get('Bell market') for row in (a,b)],
            changedIDs=sorted(int(j) for j in a['coverage'].keys()|b['coverage'].keys()
                              if a['coverage'].get(j)!=b['coverage'].get(j))))
    save(RESULTS/'visibility17'/arm/(name+'.json'),meta)
    return meta


def audit(arm='id17',partial=False):
    data=[]
    for _,a,l in plan(['depth']):
        if a!='idC':continue
        if partial and not all(ready(b,l) for b in (a,arm,*(['CX','X17'] if l.startswith('far') else []))):
            continue
        r=compare(l,arm)
        frames=r['comparisons']
        print(l,len(frames),sum(v['pixelDelta'] for v in frames),frames[-1]['market'],flush=True)
        data.append(r)
    if not data:return
    steps=[f for r in data for f in r['comparisons']]
    total=dict(arm=arm,scenes=len(data),aligned=len(steps),unmatched=sum(len(r['mismatchedUpdates']) for r in data),
        old=sum(x['old'] for x in steps),new=sum(x['new'] for x in steps),
        changedPixels=sum(x['pixelDelta'] for x in steps),changedFrames=sum(bool(x['pixelDelta']) for x in steps),
        buildingsByLOD=np.sum([f['newByLOD'] for f in steps],axis=0).tolist(),
        market={r['label'].split('-')[0]:r['comparisons'][-1]['market'] for r in data if 'scene' in r})
    print({k:v for k,v in total.items() if k!='market'},flush=True)
    save(RESULTS/'tables'/('visibility-'+arm+'.json'),total)
    if not partial:assert len(data)==22
    return total

if __name__=='__main__':
    args=[v for v in sys.argv[1:] if not v.startswith('--')]
    audit(*(args or ['id17']),partial='--partial' in sys.argv)
