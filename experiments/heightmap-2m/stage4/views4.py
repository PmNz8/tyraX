"""Verify every Stage 4 surface and RGB sample against the measured Stage 3 camera.
Only transfer full-grid reference metrics when both inputs to the rasterizer match exactly.
"""
from screen import *
from PIL import Image,ImageDraw

def pairs(w,tag):
    a=archive3(w);b=runs(w,tag)
    for mode,cases in [('',('central','legacy')),('-film',('flight','turn','lap','cross','pressure-turn','recovery-cross')),
                       ('-fast',('T2-1','T340-1')),('-object',('central',)),('-live',('central',)),('-reveal',('pivot','release-pivot'))]:
        for case in cases:
            key=mode[1:] if mode in ('-object','-live') else case
            yield key,a.with_name(a.name+mode)/case,b.with_name(b.name+mode)/case

def validate(w,tag):
    setup(w)
    ref=S3/'results'
    for line in (ref/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split()
        if name in ('visuals.zip','visual.json','measurements.zip'):assert sha(ref/name)==digest
    assert sha(S3.parent/'inputs/HEIGHT.BIN')==read(ref/'manifest.json')['height']
    old=read(ref/'visual.json')
    out=w/'stage4/visual'
    out.mkdir(parents=True,exist_ok=True)
    stats={}
    paths={}
    examples=[('flight',308),('turn',1188),('pivot',600),('live',1096),('T340-1',1080),('recovery-cross',182)]
    board=Image.new('RGB',(3*448,472*len(examples)),(19,26,34))
    draw=ImageDraw.Draw(board)
    with zipfile.ZipFile(ref/'visuals.zip') as archive:
        for key,a,b in pairs(w,tag):
            hist=json.loads(archive.read(key+'.json'))
            xyz,base,records,images=visual.frames(a)
            cc,trial,proposed,shots=visual.frames(b)
            assert np.array_equal(xyz,cc) and visual.digest(cc)==hist['camera']
            assert records.keys()==proposed.keys() and set(map(str,records))==hist['frames'].keys()
            assert images.keys()==shots.keys() and set(map(str,images))==hist['RGB'].keys()
            paths[key]=b
            d=stats[key]=dict(camera=hist['camera'],pairs=len(records),rgb=len(images),changedRGB=0,changedRecords=0,
                              frames={},shots={},**compare(base,trial))
            for f,rows in records.items():
                rec=hist['frames'][str(f)]
                assert visual.digest(rows)==rec['hashes'][1] and np.array_equal(cc[f],rec['pose'])
                identical=np.array_equal(rows,proposed[f])
                d['changedRecords']+=int(not identical)
                d['frames'][f]=dict(equal=identical,digest=visual.digest(proposed[f]))
            for f,img in images.items():
                assert visual.digest(img)==hist['RGB'][str(f)]['hashes'][1]
                changed=visual.region(np.any(img!=shots[f],axis=2))
                d['shots'][f]=dict(sha256=visual.digest(shots[f]),changed=changed)
                d['changedRGB']+=changed['count']
                if (key,f) in examples:
                    i=examples.index((key,f))
                    for j,(s,pic) in enumerate([('Stage 3',img),('Stage 4',shots[f]),('RGB absolute difference',np.abs(img.astype(int)-shots[f]).astype('u1'))]):
                        draw.text((j*448+8,i*472+5),f'{key}  /  {f}  /  {s}',fill='white')
                        board.paste(Image.fromarray(pic),(j*448,i*472+24))
            print(key,d['pairs'],d['rgb'],d['changedRecords'],d['changedRGB'],d['output'],flush=True)
            assert not d['changedRecords'] and not d['output'], 'Changed surface requires fresh rasterization'
            # The Stage 3 input hash includes every submitted height, packed strip
            # check, cull and mask. All reference and drawn depths follow exactly.
            d['fullGrid']=dict((k,old[key][k]) for k in ('bands','skylineP95','skylineP99','skylineMax','missing','extra',
                   'interiorMissing','interiorExtra','aboveTolerance','historical','images'))
            for field in ('edges','culled','suspect','partial','over1mm','fullLOD0','maxEdge'):d[field]=old[key][field]
            assert d['edges']==sum(item['edges'] for item in hist['Stage3Edges'].values())
    for normal,test in [('turn','pressure-turn'),('cross','recovery-cross'),('pivot','release-pivot'),('central','object'),('central','live')]:
        cam,_,a,rgb=visual.frames(paths[normal])
        cc,_,b,shots=visual.frames(paths[test])
        assert np.array_equal(cam,cc) and a.keys()==b.keys() and rgb.keys()==shots.keys()
        cols=[0,1,2,3,4,*range(7,96)]
        equal=[k for k in a if np.array_equal(a[k][:,cols],b[k][:,cols])]
        delta={str(k):visual.region(np.any(rgb[k]!=shots[k],axis=2)) for k in rgb}
        stats[test]['relativeToNormal']=dict(surfaces=equal,rgbChanges=delta)
        if normal=='central':assert len(equal)==len(a) and all(v['count'] for v in delta.values())
        else:
            assert equal==old[test]['Stage3VsNormal']['identicalSurfaces']
            assert [int(f) for f,x in delta.items() if not x['count']]==old[test]['Stage3VsNormal']['identicalRGB']
    board.save(out/'comparisons.png')
    save(out/'visual.json',stats)
    print('Totals',[(k,sum(v[k] for v in stats.values()))for k in ('pairs','rgb','changedRecords','changedRGB','edges','suspect')])
if __name__=='__main__':validate(Path(sys.argv[1]).resolve(),sys.argv[2])
