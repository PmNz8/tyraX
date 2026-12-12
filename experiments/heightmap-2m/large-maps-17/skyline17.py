"""Measure the Bell market silhouette in regular, fogged GS frames.

Opaque ID passes select pairs of pixels without consulting their brightness.
Read only the production colour captures for the contrast estimates.
"""
import hashlib
import numpy as np
from pixels16 import world_for
from visibility17 import identity
from visual17 import sources, frame, SIDE, matched
from cost17 import OUT, RESULTS, save, read_json

SIDES = ['C16b','C17']
WEIGHTS = np.array([.2126,.7152,.0722])


def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def outline(raster, mask):
    """Directed links from a building pixel to a non-building screen neighbour."""
    y,x = np.nonzero(mask)
    samples = []
    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
        v,u = y+dy,x+dx
        ok = (v>=0)&(u>=0)&(v<raster.shape[0])&(u<raster.shape[1])
        edge = np.stack((y[ok], x[ok], v[ok], u[ok]),axis=1)
        samples.append(edge[raster[edge[:,2],edge[:,3]]==0])
    pairs = np.concatenate(samples)
    assert len(np.unique(pairs,axis=0))==len(pairs)
    return pairs.transpose()


def stats(values):
    distances = np.abs(values)
    q25, q50, q75 = np.percentile(distances,[25,50,75])
    return dict(mean=float(distances.mean()), median=float(q50), p25=float(q25), p75=float(q75),
                rms=float(np.sqrt((distances**2).mean())), signed=float(values.mean()))


def surroundings(raster, mask, radius=8):
    # All unordered horizontal/vertical neighbour pairs where both pixels
    # are outside every building and inside the same eight-pixel band.
    edge = 2*radius+1
    integral = np.pad(mask, ((radius+1,radius),)*2).cumsum(axis=0).cumsum(axis=1)
    window = integral[edge:,edge:]-integral[:-edge,edge:]-integral[edge:,:-edge]+integral[:-edge,:-edge]
    assert window.shape==mask.shape
    valid = (window>0)&(raster==0)
    y,x = np.nonzero(valid[:-1,:]&valid[1:,:])
    v,u = np.nonzero(valid[:,:-1]&valid[:,1:])
    return np.concatenate((np.stack((y,x,y+1,x)),np.stack((v,u,v,u+1))),axis=1)


def relative(rgb, neighbours, contrasts):
    y,x,v,u = neighbours
    values = (rgb[y,x].astype(float)-rgb[v,u].astype(float))@WEIGHTS
    p90 = np.percentile(np.abs(values),90)
    return dict(pairs=len(y), mean=float(np.abs(values).mean()), p90=float(p90),
                stronger=int((np.abs(contrasts)>p90).sum()))


def measure():
    SIDE.update(idC='oldID', id17='newID')
    group = None
    for a in ('idC','id17','CX','X17'):
        village, = [g for g in read_json(world_for(a))['groups'] if g['name']=='Bell market']
        if group is None:
            group = village
        assert group==village
    report = {}
    for p in sorted((RESULTS/'visibility17/id17').glob('far*.json')):
        m = read_json(p)
        k = m['scene']['frame']['k']
        item, = [v for v in m['comparisons'] if v['k']==k]
        data = sources(['idC','id17','CX','X17'],m['label'])
        assert k in matched(data)[0]
        ids = identity((data,'oldID'), k)
        assert np.array_equal(ids, identity((data,'newID'), k))
        # ID pixels in this raster are offset by one to avoid background zero.
        mask = (ids>group['first']) & (ids<=group['first']+group['count'])
        expected = item['market'][0]
        assert item['pixelDelta']==0 and item['market'][1]==expected
        assert int(mask.sum())==(expected['pixels'] if expected else 0)
        rgb = {s:frame(data,s,k)[:,:,:3] for s in SIDES}
        hashes = {s:digest(im) for s,im in rgb.items()}
        for s in SIDES:
            assert hashes[s]==m['scene']['pictures'][s]['rgbHash']
        y,x,v,u = outline(ids,mask)
        rec = dict(k=k, pixels=int(mask.sum()), edges=len(y), photo=hashes, mask=digest(mask),
                   changed=int(np.any(rgb['C16b'][mask]!=rgb['C17'][mask],axis=1).sum()))
        if len(y):
            rec['distance']=expected['distance']
            rec['bounds']=expected['bounds']
            neighbours = surroundings(ids,mask)
            gaps = {}
            for s,img in rgb.items():
                diff = img[y,x].astype(float)-img[v,u].astype(float)
                gaps[s] = diff@WEIGHTS
                rec[s]=stats(gaps[s])
                rec[s]['context']=relative(img,neighbours,gaps[s])
            change = np.abs(gaps['C17'])-np.abs(gaps['C16b'])
            rec.update(delta=float(change.mean()), increased=int((change>0).sum()),
                       decreased=int((change<0).sum()), unchanged=int((change==0).sum()))
            print(p.stem,len(y),rec['changed'],*(round(rec[s]['mean'],2) for s in SIDES),
                  *(round(rec[s]['median'],2) for s in SIDES),flush=True)
        report[p.stem] = rec
    assert len(report)==11
    save(OUT/'skyline17.json',report)


if __name__=='__main__':
    measure()
