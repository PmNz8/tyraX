"""Audit actual GS RGB, submitted surfaces, edge contacts and full source depth."""
from observe import *
import visual,edges
from PIL import Image,ImageDraw

def pairs(w):
    src=original(w)
    dst=current(w)
    for name in ('central','legacy'):yield name,src/name,dst/name
    for mode,cases in [('film',['flight','turn','lap','cross','pressure-turn','recovery-cross']),('fast',['T2-1','T340-1']),('object',['central']),('live',['central']),('reveal',['pivot','release-pivot'])]:
        left=current(w,'base-'+mode) if mode in ('live','reveal') else src.with_name(src.name+'-'+mode)
        for case in cases:
            yield mode if mode in ('live','object') else case,left/case,current(w,WIN+'-'+mode)/case

def panel(dest,imgs,ref,trial):
    from compare_cameras import view
    board=Image.new('RGB',(448*4,474),(23,29,39))
    draw=ImageDraw.Draw(board)
    for i,(name,pixels) in enumerate(zip(['Compact / GS','Stage 3 / GS','Source grid / depth','Stage 3 after morph / depth'],[*imgs,view(ref),view(trial)])):
        board.paste(Image.fromarray(pixels),(i*448,26))
        draw.text((10+i*448,6),name,fill='white')
    board.save(dest)

def audit(w,only):
    setup(w)
    import quality,depth
    cam=quality.helpers(w)
    edges.w=w
    visual.save_board=panel
    m=np.fromfile(BASE/'inputs/HEIGHT.BIN','<f4').reshape(513,513)
    historical={int(tag.split('-')[-1]):ref for tag,pose,_,ref,_ in depth.cases(w/'inputs/kit',m,None,[1092]) if tag.startswith(('L96-','A-'))}
    full=visual.native()
    out=w/'stage3/visual'
    for name,src,dst in pairs(w):
        if only and name not in only:continue
        visual.audit(w,name,src,dst,cam,depth,full,historical,out)
        p=out/(name+'.json')
        d=read(p)
        d['CompactEdges']=d.pop('H2Edges')
        d['Stage3Edges']=d.pop('compactEdges')
        d['timing']=dict(Compact=d['timing']['H2'],Stage3=d['timing']['compact'])
        for frame in d['frames'].values():
            frame['Compact']=frame.pop('H2')
            frame['Stage3']=frame.pop('compact')
            if 'oldH2' in frame:
                frame['historyCompact']=frame.pop('oldH2')
                frame['historyStage3']=frame.pop('oldCompact')
        save(p,d)

def summary(w):
    out=w/'stage3/visual'
    results={}
    for name,src,dst in pairs(w):
        d=read(out/(name+'.json'))
        edges=d['Stage3Edges'].values()
        rgb=d['RGB'];frames=d['frames']
        item=results[name]=dict(pairs=len(frames),rgb=len(rgb),changedRGB=sum(x['changed']['count'] for x in rgb.values()),
            sameRecords=d['identicalTransfers'],changedDepth=sum(not x['sameDepth'] for x in frames.values()),
            maxEdge=max(v['max'] for v in edges),**{k:sum(v[k] for v in edges) for k in ('edges','culled','suspect','partial','over1mm','fullLOD0')})
        def worst(get):
            value,key=max((get(f['Stage3']),int(k)) for k,f in frames.items())
            return dict(value=value,frame=key)
        item['bands']={}
        for band in ['0','32','96']:
            section=item['bands'][band]={}
            for k in ['p95','p99','max']:
                v=worst(lambda f:f['radial'][band].get(k,-1))
                if v['value']<0:continue
                section[k]=v
                if k=='max':
                    err=frames[str(v['frame'])]['Stage3']['radial'][band]
                    v.update(pixel=err['maxXY'],depths=err['depths'])
        for k in ('skylineP95','skylineP99','skylineMax','aOnly','qOnly'):item[k]=worst(lambda f:f[k])
        for k in ('missing','extra','interiorMissing','interiorExtra','aboveTolerance'):
            v=item[k]=worst(lambda f:f[k]['count'])
            v['bounds']=frames[str(v['frame'])]['Stage3'][k]['bounds']
        item['images']={f:frames[f]['Stage3'] for f in rgb}
        item['historical']={f:frames[f]['historyStage3'] for f in rgb if 'historyStage3' in frames[f]}
        print(name,item['pairs'],item['rgb'],item['sameRecords'],item['changedRGB'],item['changedDepth'],item['suspect'])
    paths={name:(src,dst) for name,src,dst in pairs(w)}
    for normal,pressure in [('turn','pressure-turn'),('cross','recovery-cross'),('pivot','release-pivot')]:
        for arm,p,q in zip(ARMS,paths[normal],paths[pressure]):
            cam,_,a,rgb=visual.frames(p)
            cc,_,b,shots=visual.frames(q)
            assert np.array_equal(cam,cc) and a.keys()==b.keys() and rgb.keys()==shots.keys()
            cols=[0,1,2,3,4,*range(7,96)]
            same=[k for k in a if np.array_equal(a[k][:,cols],b[k][:,cols])]
            equal=[k for k in shots if np.array_equal(shots[k],rgb[k])]
            results[pressure][arm+'VsNormal']=dict(identicalSurfaces=same,identicalRGB=equal)
            print(pressure,arm,len(same),same[:1],equal)
    for obj in ('object','live'):
        for arm,p,q in zip(ARMS,paths['central'],paths[obj]):
            cam,_,a,base=visual.frames(p)
            cc,_,b,shots=visual.frames(q)
            assert np.array_equal(cam,cc) and a.keys()==b.keys() and base.keys()==shots.keys()
            regions={k:visual.region(np.any(shots[k]!=base[k],axis=2)) for k in base}
            assert all(reg['count'] for reg in regions.values())
            results[obj][arm+'VsScene']=dict(pixels=regions,sameTerrain=all(np.array_equal(a[k],b[k]) for k in a))
            print(obj,arm,[v['count'] for v in regions.values()])
    save(out/'visual.json',results)
    sets=[('pivot',[8,9,599,600]),('flight',[123,180,308,417]),('turn',[1187,1188,1189,1193]),
          ('T2-1',[1919,1920,1925,1933]),('T340-1',[123,675,1080,1319]),('lap',[688,881,1044,1489]),
          ('lap',[120,1950,2939,3481]),('release-pivot',[599,600,601,615]),
          ('recovery-cross',[159,165,171,182]),('cross',[159,165,171,182]),('live',[1088,1092,1096,1104])]
    board=Image.new('RGB',(4*270,len(sets)*294),(21,28,39))
    draw=ImageDraw.Draw(board)
    for i,(tag,ids) in enumerate(sets):
        for j,f in enumerate(ids):
            pos=(j*270,i*294)
            draw.text((pos[0]+7,pos[1]+5),f'{tag}  /  {f}',fill='white')
            board.paste(Image.open(out/f'{tag}-{f}.png').resize((270,270),Image.Resampling.LANCZOS),(pos[0],pos[1]+24))
    board.save(out/'motion.png')

if __name__=='__main__':
    w=Path(sys.argv[1]).resolve();setup(w)
    if '--summary' not in sys.argv:audit(w,sys.argv[2:])
    if len(sys.argv)==2 or '--summary' in sys.argv:summary(w)
