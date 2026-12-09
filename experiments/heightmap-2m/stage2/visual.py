"""Compare actual submitted post-morph surfaces with H2 and all 524288 triangles."""
from measure import *
from analyze import mesh
from PIL import Image,ImageDraw
import struct
import edges

def digest(a):return hashlib.sha256(a.tobytes()).hexdigest()
def frames(path):
    h,rows,m,c,b=decode(path)
    off=h["offset"]+h["pixels"]
    n,lost=struct.unpack_from('<2I',b,off)
    records=np.frombuffer(b,'<u4',n*96,off+8).reshape(-1,96)
    assert not lost and not records[:,14].any()
    ids=[i for i,r in enumerate(rows) if r['read0']]
    assert len(ids)==h['captures']
    images=np.frombuffer(b,'u1',h['pixels'],h['offset']).reshape(-1,448,448,4)[:,:,:,:3]
    return c,rows,{int(i):records[records[:,0]==i] for i in np.unique(records[:,0])},dict(zip(ids,images))

def native():
    y=np.fromfile(BASE/'inputs/HEIGHT.BIN','<f4')
    z,x=np.indices((513,513))
    vertices=np.column_stack([x.ravel()*2-512,y,z.ravel()*2-512]).astype(float)
    start=(z*513+x)[:-1,:-1].reshape(-1,1)
    faces=(start+np.array([0,513,1,1,513,514])).reshape(-1,3).astype(np.int32)
    assert len(faces)==524288
    return [(vertices,faces)]

def surfaces(rec,row):
    meshes=[mesh(p) for p in rec if p[4]!=16]
    assert sum(len(f) for v,f in meshes)==row['triangles']
    return meshes

def region(mask):
    y,x=np.nonzero(mask)
    return dict(count=len(y),bounds=[int(x.min()),int(y.min()),int(x.max()),int(y.max())] if len(y) else None)

def compare(cam,depth,ref,trial):
    from coverage import inner
    from matched_turns import dist2D
    a,b=ref>0,trial>0
    joint=a&b
    err=np.zeros_like(ref)
    err[joint]=np.abs(1/ref[joint]-1/trial[joint])
    result=depth.metrics(cam,ref,trial)
    result.update(missing=region(a&~b),extra=region(b&~a),interiorMissing=region(inner(a)&inner(~b)),
         interiorExtra=region(inner(b)&inner(~a)),aboveTolerance=region(err>.0001))
    top=lambda v:np.where(v.any(axis=0),v.argmax(axis=0),448)
    skyline=np.abs(top(a)-top(b))
    result['skylineP99']=float(np.percentile(skyline,99))
    result['skylineX']=int(np.argmax(skyline))
    rad=dist2D(cam,ref)
    for lo,hi in [(0,32),(32,96),(96,np.inf)]:
        band=result['radial'][str(lo)]
        if not band['joint']:continue
        y,x=np.unravel_index(np.where(joint&(rad>=lo)&(rad<hi),err,-1).argmax(),err.shape)
        band['maxXY']=[int(x),int(y)]
        band['depths']=[float(1/ref[y,x]),float(1/trial[y,x])]
    return result

def visible(cam,depth,geometry,sky):
    raw=depth.image(cam,geometry)
    return np.where(depth.visible_ground(raw,sky),raw,0)

def save_board(dest,imgs,ref,trial):
    from compare_cameras import view
    board=Image.new('RGB',(448*4,474),(23,29,39))
    draw=ImageDraw.Draw(board)
    for i,(name,pixels) in enumerate(zip(['H2 control / GS','Compact / GS','All 524288 triangles / depth','Compact after morph / depth'],[*imgs,view(ref),view(trial)])):
        board.paste(Image.fromarray(pixels),(i*448,26))
        draw.text((10+i*448,6),name,fill='white')
    board.save(dest)

def audit(w,case,src,dst,cam,depth,full,historical,output):
    output.mkdir(exist_ok=True,parents=True)
    c,r,A,images=frames(src);cc,rr,B,shots=frames(dst)
    assert np.array_equal(c,cc) and A.keys()==B.keys() and images.keys()==shots.keys()
    assert set(images)<=set(A)
    out=dict(poses=len(c),camera=digest(c),changes=differences(r,rr),frames={},RGB={},timing={})
    same=all(np.array_equal(A[k],B[k]) for k in A)
    out['identicalTransfers']=same
    for name,p,rows in [('H2',src,r),('compact',dst,rr)]:
        if name=='H2' and same:continue
        edges.audit(p)
        out[name+'Edges']=read(p/'edges.json')
        out['timing'][name]=quant([x['work']/MS for x in rows[1:]])
    if same:
        out['H2Edges']=out['compactEdges']
        out['timing']['H2']=quant([x['work']/MS for x in r[1:]])
    for f,records in A.items():
        cam.set_camera(c[f].astype(float))
        sky=depth.sky_depth(cam)
        ref=visible(cam,depth,full,sky)
        a=visible(cam,depth,surfaces(records,r[f]),sky)
        b=a if np.array_equal(records,B[f]) else visible(cam,depth,surfaces(B[f],rr[f]),sky)
        source=compare(cam,depth,ref,a)
        shot=dict(pose=c[f].tolist(),H2=source,compact=source if b is a else compare(cam,depth,ref,b),
            sameDepth=np.array_equal(a,b),sameRecords=np.array_equal(records,B[f]),
            hashes=[digest(records),digest(B[f])],sourceHash=digest(ref),depthHashes=[digest(a),digest(b)])
        if not shot['sameDepth']:shot['regression']=compare(cam,depth,a,b)
        if f in images:
            diff=np.abs(images[f].astype(int)-shots[f])
            out['RGB'][f]=dict(hashes=[digest(images[f]),digest(shots[f])],changed=region(diff.max(axis=2)>0),max=int(diff.max()),
                               readMs=[(x[f]['read1']-x[f]['read0'])/MS for x in (r,rr)])
            Image.fromarray(shots[f]).save(output/f'{case}-{f}.png')
            save_board(output/f'{case}-{f}-panel.png',[images[f],shots[f]],ref,b)
            if case in ('central','legacy'):
                past=visible(cam,depth,historical[f],sky)
                shot['oldH2']=compare(cam,depth,past,a)
                shot['oldCompact']=compare(cam,depth,past,b)
        out['frames'][f]=shot
    save(output/(case+'.json'),out)
    print(case,'pairs',len(A),'identical depth',sum(v['sameDepth'] for v in out['frames'].values()),
          'changed RGB pixels',sum(v['changed']['count'] for v in out['RGB'].values()),'unchanged records',same,flush=True)

def main(w,which):
    setup(w)
    sys.path.insert(0,str(w/'q/experiments/terrain-dvd-stage7'))
    import quality,depth
    cam=quality.helpers(w)
    edges.w=w
    m=np.fromfile(BASE/'inputs/HEIGHT.BIN','<f4').reshape(513,513)
    historical={int(tag.split('-')[-1]):ref for tag,pose,_,ref,_ in depth.cases(w/'inputs/kit',m,None,[1092]) if tag.startswith(('L96-','A-'))}
    full=native()
    old=frozen(w)
    runs=w/'runs'
    output=w/'stage2/visual'
    for case in which or ['central','legacy','flight','turn','lap','cross','pressure-turn','recovery-cross','object','T2-1','T340-1']:
        if case in ('central','legacy'):src,dst=old/'H2'/case,runs/'s2-compact'/case
        elif case=='object':src,dst=old/'object/central',runs/'s2-compact-object/central'
        elif case.startswith('T'):src,dst=runs/'s2-base-fast'/case,runs/'s2-compact-fast'/case
        else:src,dst=runs/'s2-base-film'/case,runs/'s2-compact-film'/case
        audit(w,case,src,dst,cam,depth,full,historical,output)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(),sys.argv[2:])
