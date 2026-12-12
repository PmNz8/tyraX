"""Image measurements on the PS2 GS buffers. No resynthesis of game frames."""
import sys
import numpy as np
from visual17 import sources,matched,q,replay,frame,read_json,WORK,RESULTS,save,sample,sha
from matrix17 import plan
Y=np.array([.2126,.7152,.0722])

def dist(x):
    a=np.asarray(x)
    return dict(n=len(a),minimum=float(a.min()),mean=float(a.mean()),
          p50=float(np.median(a)),p95=float(np.percentile(a,95)),p99=float(np.percentile(a,99)),
          peak=float(a.max()))

def edges():
    src=WORK/'build'/'play17'/'material.bin'
    buf=np.fromfile(src,dtype='u1')
    assert sha(src)==read_json(RESULTS/'play17/build.json')['material17']
    tex=buf[20800:86336].reshape(256,256)
    perm=np.arange(256)
    perm=(perm&~24)|((perm&8)<<1)|((perm&16)>>1)
    clut=buf[86336:87360].reshape(256,4)[perm,:3].astype(float)
    levels=buf[87360:120128].reshape(256,128)
    result=[]
    for level,grid in enumerate((tex,levels[:128],levels[128:192,:64],levels[192:224,:32])):
        w=len(grid)//2
        tiles=[grid[(i//2)*w:(i//2+1)*w,(i%2)*w:(i%2+1)*w] for i in range(4)]
        assert all(np.all(t//64==i) for i,t in enumerate(tiles))
        rows=np.stack([r for t in tiles for r in (t[0],t[-1],t[:,0],t[:,-1])])
        rows=np.concatenate([rows,rows[:,::-1]])
        # Conservative spread across all edges, classes and orientations.
        # RGB scales differ slightly per material even for a common neutral line.
        diff=np.ptp(clut[rows],axis=0)
        luma=np.ptp(clut[rows]@Y,axis=0)
        grain=[float(np.std(clut[t]@Y)) for t in tiles]
        result.append(dict(level=level,size=w,luma=dist(luma),maxRGB=float(diff.max()),grain=grain))
    assert result[-1]['maxRGB']==0 and max(result[-1]['grain'])<1e-5
    return result

def lagstats(x,lags):
    # Evaluate an integer-pixel displacement (one nearest sample, no warp).
    # Subtract row means on the common overlap. Keep low-frequency variation.
    output=[]
    j=np.arange(x.shape[1])
    for offset in lags:
        shifted=j[None,:]+offset[:,None]
        valid=(shifted<x.shape[1])&(abs(j-216)>13)&(abs(shifted-216)>13)
        y=np.take_along_axis(x,np.minimum(x.shape[1]-1,shifted),1)
        n=valid.sum(axis=1)
        assert np.min(n)>=24
        a=(x-(x*valid).sum(1)[:,None]/n[:,None])*valid
        b=(y-(y*valid).sum(1)[:,None]/n[:,None])*valid
        den=np.sqrt((a*a).sum(1)*(b*b).sum(1))
        assert den.min()>0
        output.append(np.column_stack(((a*b).sum(1)/den,np.sum(abs(x-y)*valid,axis=1)/n,n)))
    return np.stack(output)

def repeat():
    # A plane, clear of the rider and settlements, gives a known conversion
    # from world-X to horizontal pixels throughout each row.
    label='plane-sun_10_1_3_1030'
    images=sources(['control17','light17','flat17'],label)
    ticks,_,_=matched(images)
    sim=replay()
    line=np.arange(370,440)
    f=224*np.sqrt(3.)
    offsets=np.arange(4,66,2)
    items={key:[] for key in images}
    spreads={key:[] for key in images}
    for k in ticks:
        for i in (k-1,k):
            r=images['C17']['rows'][i]
            assert r['yaw']==90 and r['decor']==0
            rad=np.radians(r['pitch'])
            depth=r['eye']/(np.sin(rad)+(line-223.5)*np.cos(rad)/f)
            x=r['x']-np.linspace(-216,216,49)*depth[:,None]/f
            z=r['z']+depth*(np.cos(rad)-(line-223.5)*np.sin(rad)/f)
            q.rebuild(sim,r,None)
            y=sample(sim.draw,x.ravel(),np.broadcast_to(z[:,None],x.shape).ravel())
            assert np.max(abs(y))<.0001
        lag=np.rint(f*offsets[:,None]/depth[None,:]).astype(int)
        for key in images:
            values=frame(images,key,k)[line,8:-8,:3]@Y
            spreads[key].append(float(np.std(values)))
            items[key].append(lagstats(values,lag))
    out=dict(label=label,ticks=ticks,lines=[370,439],columns=[8,439],excludedCenter=27,
             strideMetres=offsets.tolist(),observations={})
    for key in items:
        a=np.concatenate(items[key],axis=1)
        out['observations'][key]=dict(rowCount=a.shape[1],frameSD=dist(spreads[key]),
            correlation=[dist(x[:,0]) for x in a],mad=[dist(x[:,1]) for x in a],
            comparisons=[int(x[:,2].sum()) for x in a])
        print(key,[(int(x),round(float(a[i,:,0].mean()),4),round(float(a[i,:,1].mean()),3))
              for i,x in enumerate(offsets) if x in (16,30,32,34,64)],flush=True)
    return out

def changes(a,b):
    # Actual sample-to-sample luma variation. Includes deliberate animation,
    # motion, perspective and disocclusion. It is not a flicker classifier.
    diff=abs((a[:,:,:3].astype('f4')-b[:,:,:3])@Y)
    return float(diff.mean()),float((diff>24).mean()),float((diff>64).mean())

def temporal():
    output={}
    groups=['trace','film','flyby']
    jobs={}
    for group,arm,label in plan(groups):
        if label.startswith('long'):continue
        jobs.setdefault(label,[]).append(arm)
    for label,arms in jobs.items():
        name=label.split('-')[0]
        record=read_json(RESULTS/'visual17/films'/(name+'.json'))
        data=sources(arms,label)
        values={}
        ticks=range(record['start'],record['end']+1,record['stride'])
        assert set(ticks)<=set(record['matched'])
        for key in ('C16b','C17'):
            sub=data[key]
            assert sub['hash']==record['sources'][key]['sha256']
            a=sub['images']
            start=sub['ticks'].index(ticks[0])
            change=np.array([changes(a[i-1],a[i]) for i in range(start+1,start+len(ticks))])
            values[key]=dict(meanAbsoluteChange=dist(change[:,0]),fractionOver24=dist(change[:,1]),
                             fractionOver64=dist(change[:,2]),worst=ticks[1+int(change[:,0].argmax())])
        output[name]=dict(step=record['stride'],start=ticks[0],last=ticks[-1],statistics=values)
        print(name,len(ticks),*[round(v['meanAbsoluteChange']['mean'],2) for v in values.values()],flush=True)
    save(RESULTS/'tables/temporal17.json',output)

if __name__=='__main__':
    args=sys.argv[1:] or ['still','film']
    if 'still' in args:
        edge=edges()
        print('Maximum CLUT edge spread',[(r['size'],r['luma']['peak'],r['maxRGB']) for r in edge],flush=True)
        save(RESULTS/'tables/appearance17.json',dict(edges=edge,lag=repeat()))
    if 'film' in args:temporal()
