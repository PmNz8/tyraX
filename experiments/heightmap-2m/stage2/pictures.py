"""Summarize matched image pairs and preserve the locations of outliers."""
from measure import *
from PIL import Image,ImageDraw,ImageChops

def summarize(w):
    vis=w/'stage2/visual'
    groups=['central','legacy','flight','turn','lap','cross','pressure-turn','recovery-cross','object','T2-1','T340-1']
    result={}
    for name in groups:
        d=read(vis/(name+'.json'))
        frames=d['frames'];rgb=d['RGB'];edges=d['compactEdges']
        item=result[name]=dict(pairs=len(frames),rgb=len(rgb),changedRGB=sum(x['changed']['count'] for x in rgb.values()),
            sameRecords=d['identicalTransfers'],changedDepth=sum(not x['sameDepth'] for x in frames.values()),
            maxEdge=max(v['max'] for v in edges.values()),**{k:sum(v[k] for v in edges.values()) for k in ('edges','culled','suspect','partial','over1mm','fullLOD0')})
        def worst(get):
            value,key=max((get(f['compact']),int(k)) for k,f in frames.items())
            return dict(value=value,frame=key)
        item['bands']={}
        for band in ['0','32','96']:
            out=item['bands'][band]={}
            for k in ['p95','p99','max']:
                v=worst(lambda f:f['radial'][band].get(k,-1))
                if v['value']<0:continue
                out[k]=v
                if k=='max':
                    src=frames[str(v['frame'])]['compact']['radial'][band]
                    v.update(pixel=src['maxXY'],depths=src['depths'])
        for k in ('skylineP95','skylineP99','skylineMax','aOnly','qOnly'):item[k]=worst(lambda f:f[k])
        for k in ('interiorMissing','interiorExtra'):item[k]=worst(lambda f:f[k]['count'])
        item['images']={f:frames[f]['compact'] for f in rgb}
        item['historical']={f:frames[f]['oldCompact'] for f in rgb if 'oldCompact' in frames[f]}
        print(name,item['pairs'],item['rgb'],item['changedRGB'],item['changedDepth'],item['sameRecords'],item['maxEdge'],item['suspect'])
    from visual import frames as capture
    setup(w)
    # Compare visible geometry after the stress, ignoring only surface/bank serial numbers.
    for normal,pressure in [('turn','pressure-turn'),('cross','recovery-cross')]:
        for arm in ['base','compact']:
            path=w/'runs'/('s2-'+arm+'-film')
            cam,_,a,rgb=capture(path/normal)
            cc,_,b,shots=capture(path/pressure)
            assert np.array_equal(cam,cc) and a.keys()==b.keys() and rgb.keys()==shots.keys()
            cols=[0,1,2,3,4,*range(7,96)]
            same=[k for k in a if np.array_equal(a[k][:,cols],b[k][:,cols])]
            equal=[k for k in shots if np.array_equal(shots[k],rgb[k])]
            result[pressure][arm+'VsNormal']=dict(identicalSurfaces=same,identicalRGB=equal)
            print(pressure,arm,len(same),same[:1],equal)
    save(vis/'visual.json',result)
    sets=[('flight',[123,180,308,417]),('turn',[1186,1187,1188,1193]),('lap',[120,881,1489,1950]),('lap',[1044,688,2939,3481]),
          ('T2-1',[1919,1920,1925,1933]),('T340-1',[123,675,1080,1319]),
          ('recovery-cross',[159,165,171,182]),('cross',[159,165,171,182])]
    board=Image.new('RGB',(4*288,len(sets)*312),(21,28,39))
    draw=ImageDraw.Draw(board)
    for i,(tag,ids) in enumerate(sets):
        for j,f in enumerate(ids):
            pos=(j*288,i*312)
            draw.text((pos[0]+7,pos[1]+5),f'{tag}  /  {f}',fill='white')
            board.paste(Image.open(vis/f'{tag}-{f}.png').resize((288,288),Image.Resampling.LANCZOS),(pos[0],pos[1]+24))
    board.save(vis/'motion.png')
    print('object',ImageChops.difference(Image.open(vis/'central-1088.png'),Image.open(vis/'object-1088.png')).getbbox())
if __name__=='__main__':summarize(Path(sys.argv[1]).resolve())
