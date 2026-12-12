"""Audit emitted post-budget colours and texture coordinates outside the guest."""
from functools import lru_cache
import sys,struct,gzip
import numpy as np
from bake17 import BAKE,save,sha
from lab16 import RESULTS, read, read_json
N=16385

@lru_cache(maxsize=1)
def field(mode):
    # Sequential input before sparse probes on spinning disks.
    folder=BAKE/mode
    palette=np.fromfile(folder/'palette.bin','u1').reshape(256,4)[:,:3].astype(float)
    codes=np.fromfile(folder/'index.bin','u1').reshape(N,N)
    kind=np.fromfile(BAKE/'albedo.bin','u1').reshape(N,N,4)[4::8,4::8,3].copy()
    return codes,palette,kind

def reference(r,mask,codes,pal,points):
    # The coarsest grid introducing an XZ location owns its interpolation.
    # A missing neighbour on an interior seam contributes phase zero. At a
    # world edge only the in-bounds grid participates. Use the actual cut.
    levels={}
    for i,(tag,q) in enumerate(r['active']):
        if mask>>i&1:levels[int(tag)]=int(q)
    assert len(levels)==mask.bit_count()
    if not r['pressure']:assert len(levels)==r['n']
    partial=0
    @lru_cache(maxsize=None)
    def value(x,z):
        nonlocal partial
        native=pal[codes[z>>1,x>>1]]
        # 256 m base, then seven midpoint refinements.
        if (x|z)&255==0:return native
        bit=(x|z)&-(x|z)
        level=bit.bit_length()
        width=bit*8
        side=32768//width
        u=x//width;v=z//width
        u0=max(0,(x-1)//width);v0=max(0,(z-1)//width)
        w=16
        for a in range(u0,min(u+1,side)):
            for b in range(v0,min(v+1,side)):
                w=min(w,levels.get((level<<24)|(a<<12)|b,0))
        if w==16:return native
        dx=x&bit;dz=z&bit
        initial=(value(x+dx,z-dz)+value(x-dx,z+dz))*.5
        if w:partial+=1
        return initial+(w/16.)*(native-initial)
    expected=np.array([value(int(x),int(z)) for x,z in points])
    value.cache_clear()
    return expected,partial

def stretch(vertices,samples):
    # The Jacobian of horizontal grain mapped onto heightfield triangles
    # has singular values 1 and area3D / projectedArea. Report this only
    # for real detail draws and omit neutral fillers.
    uv=samples.reshape(-1,3,2)
    detail=~(np.all(uv==65535,axis=(1,2))|np.all(uv==8,axis=(1,2)))
    tri=vertices.reshape(-1,3,4)[detail,:,:3].astype(float)
    if not len(tri):return dict(n=0)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    assert np.all(normal[:,1]!=0)
    ratio=np.linalg.norm(normal,axis=1)/np.abs(normal[:,1])
    return dict(n=len(tri),mean=float(ratio.mean()),over15=int((ratio>1.5).sum()),
                over2=int((ratio>2).sum()),maximum=float(ratio.max()))

def uvcheck(xz,samples,types):
    xyz=xz.reshape(-1,3,2)
    uv=samples.reshape(-1,3,2).astype(int)
    off=np.all(uv==65535,axis=(1,2))
    plain=np.all(uv==8,axis=(1,2))
    detail=~(off|plain)
    pos=xyz[detail]
    if not len(pos):return 0,0,0
    anchor=pos.sum(axis=1)//48
    a,b=anchor.T
    h=(a.astype(np.int64)*0xd6e8fe2d+b.astype(np.int64)*0xba55ad5b)&0xffffffff
    rotation=(h^(h>>11))&3
    kind=types[b,a].astype(int)
    rel=pos-16*anchor[:,None,:]
    assert rel.min()>=0 and rel.max()<=16
    xy=np.where((rotation&1)[:,None,None].astype(bool),rel[:,:,::-1],rel)
    flip=np.stack([rotation&2,(rotation&1)^((rotation>>1)&1)],axis=1).astype(bool)
    st=np.where(flip[:,None,:],16-xy,xy)
    target=8+np.stack([kind&1,kind>>1],axis=1)[:,None,:]*2048+127*st
    error=np.abs(target-uv[detail])
    return int(detail.sum()),int(error.max()),int(np.count_nonzero(error))

def inspect(arm,label):
    root=RESULTS/arm/label
    _,_,rows=read(root)
    raw=root/'H17.bin.gz'
    loc=root/'H6.xyz.gz'
    build=read_json(root.parent/'build.json')
    codes,palette,types=field(build['bake17'])
    curve=build.get('recovery17','off')
    if curve!='off':
        from settling17 import Recovery,CANDIDATES
        from stability17 import q,baseline,selected
        sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
        history=Recovery(*CANDIDATES[curve])
    frames=[]
    with gzip.open(raw) as stream,gzip.open(loc) as xyz:
        for r in rows:
            if curve!='off':
                if r['pressure']:q.rebuild(sim,r,None)
                fitted=selected(sim.draw if r['pressure'] else None,r)
                r=history.step(r,fitted)
            if not r['witness']:continue
            k,n,segments,resident,submits=struct.unpack('<5I',stream.read(20))
            assert k==r['k'] and n==3*r['tri'] and resident and n<=21504
            cut=int.from_bytes(stream.read(24),'little')
            if curve!='off':assert fitted==cut,(arm,label,k,'post-cap mask')
            samples=np.frombuffer(stream.read(10*n),'<u2').reshape(n,5)
            vertices=np.frombuffer(xyz.read(16*n),'<f4').reshape(n,4)
            xz=vertices[:,[0,2]].astype(np.int32)+16384
            assert np.all(xz==vertices[:,[0,2]]+16384) and np.all(xz%2==0)
            coord=xz[:,0]*65536+xz[:,1].astype(np.int64)
            # Equal positions include split triangles, row- and quad-fast
            # paths, the flat part of the world and cross-page repeats.
            _,first,reverse,count=np.unique(coord,return_index=True,return_inverse=True,return_counts=True)
            distinct=xz[first]
            rgb=samples[:,:3].astype(float)/256.
            expected,partial=reference(r,cut,codes,palette,distinct)
            err=np.abs(rgb-expected[reverse])
            seam=np.abs(rgb-rgb[first[reverse]])
            detail,uv,wrong=uvcheck(xz,samples[:,3:],types)
            item=dict(k=k,triangles=n//3,pressure=r['pressure'],unique=len(count),repeated=int((count-1).sum()),
                interpolated=partial,segments=segments,textured=detail,submits=submits,
                maxColorError=float(err.max()),badColors=int(np.sum(err>.004)),
                maxSeam=float(seam.max()),badSeams=int(np.sum(seam>.004)),maxUV=uv,badUV=wrong,
                projection=stretch(vertices,samples[:,3:]))
            assert detail==item['projection']['n']
            frames.append(item)
            if item['badSeams'] or item['badUV'] or item['badColors']:
                i=int(np.argmax(err.max(axis=1)))
                item.update(position=xz[i].tolist(),value=rgb[i].tolist(),expect=expected[reverse[i]].tolist())
        assert not xyz.read(1) and not stream.read(1)
    assert frames
    record=dict(arm=arm,label=label,recovery=curve,evidence=sha(raw),xyz=sha(loc),trace=sha(root/'H6.bin.gz'),frames=frames)
    save(RESULTS/'shade17'/arm/(label+'.json'),record)
    print(arm,label,len(frames),sum(a['triangles'] for a in frames),
          max(a['maxColorError'] for a in frames),max(a['maxSeam'] for a in frames),max(a['maxUV'] for a in frames),flush=True)
    return record

if __name__=='__main__':
    for job in sys.argv[1:]:
        a,*labels=job.split(':')
        for label in labels or sorted(p.parent.name for p in (RESULTS/a).glob('*/H17.bin.gz')):
            report=inspect(a,label)
            bad=[i for i in report['frames'] if i['badColors'] or i['badUV'] or i['badSeams']]
            assert not bad,bad[:2]
