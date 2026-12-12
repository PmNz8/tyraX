"""Offline packed library. Keep the original poses, ordered triangle corners and UVs."""
import math
import struct
import numpy as np
from paths16 import *
from assets16 import load_meshes
from places16 import places


def surface(h, x, z, step=2):
    # Triangles use the anti-diagonal, as in anchors11 and the terrain emitter.
    u,v=x/step,z/step
    a,b=np.floor(u).astype(int),np.floor(v).astype(int)
    fx,fz=u-a,v-b
    n=step//2
    i,j=a*n,b*n
    return np.where(fx+fz<=1,(1-fx-fz)*h[j,i]+fx*h[j,i+n]+fz*h[j+n,i],
                    (fx+fz-1)*h[j+n,i+n]+(1-fx)*h[j+n,i]+(1-fz)*h[j,i+n])


def pack_meshes(models):
    uv=np.unique(np.vstack([m[:,3:] for chain in models.values() for m in chain]),axis=0)
    palette={tuple(row):j for j,row in enumerate(uv)}
    assert len(uv)<=256
    coords=np.ones((len(uv),4),'<f4')
    coords[:,:2]=uv
    tables=[]
    xyz=[]
    refs=[]
    for chain in models.values():
        for m in chain:
            points,p=np.unique(m[:,:3],axis=0,return_inverse=True)
            st,t=np.unique(m[:,3:],axis=0,return_inverse=True)
            assert len(st)<=64 and len(points)<=287
            local=[palette[tuple(row)] for row in st]
            packed=((p.ravel()<<6)|t.ravel()).astype('<u2')
            # Decode through the exact two indirections used in the EE loop.
            assert np.array_equal(points[packed>>6],m[:,:3])
            assert np.array_equal(uv[np.take(local,packed&63)],m[:,3:])
            tables.append(struct.pack("<4H64s",len(xyz),len(points),len(refs),len(m),bytes(local)))
            xyz.extend(points)
            refs.extend(packed)
    assert len(refs)<65536 and len(xyz)<65536
    sizes=dict(coords=len(uv),meshes=len(tables),points=len(xyz),refs=len(refs),
               aligned=len(refs)+(-len(refs))%8)
    refs.extend([0]*(sizes["aligned"]-len(refs)))
    return (coords.tobytes()+b"".join(tables)+np.array(xyz,'<f4').tobytes()+
            np.array(refs,'<u2').tobytes()),sizes


def box(lo,hi):
    return [*((lo+hi)*.5),*((hi-lo)*.5+.03)]


def interval(kind,height,scale):
    # A steeple loses considerably more silhouette than an ordinary gable.
    span=max(4.,height)
    near=min(112.,45.+4.*span)
    mid=min(368.,123.+14.*span)
    if kind==10:
        mid=400.
    # Stagger the outer boundary, with the largest landmarks retained longest.
    reach=round(min(1570.,680.+57.*span))
    return round(near),round(mid),reach


def foundation(h,chain,x,z,c,s,scale,kind):
    allp=np.vstack([m[:,:3] for m in chain]).astype(np.float64)
    dx,dy,dz=allp.T
    xp=x+dx*c-dz*s
    zp=z+dz*c+dx*s
    atGround=dy==0
    xx,zz=xp[atGround],zp[atGround]
    assert min(min(xp),min(zp))>0 and max(max(xp),max(zp))<32768
    center=float(surface(h,x,z))
    ground=surface(h,xx,zz)
    # One permanent level across all three representations. Sink only vertices
    # originally on the base, leaving the upper walls and roof undistorted.
    lift=min(1.,.04+.56*max(0.,max(ground)-center))
    base=center+lift
    lower=[float(surface(h,xx,zz,step).min()) for step in (2,4,8,16,32,64,128)]
    floor=min(center-.2,min(lower[:6])-.22)
    low=np.array([xp.min(),floor,zp.min()])
    high=np.array([xp.max(),base+dy.max()*scale,zp.max()])
    near,mid,reach=interval(kind,dy.max()*scale,scale)
    return dict(pivot=center,base=float(base),foot=float(floor),minima=lower,
                low=low.tolist(),high=high.tolist(),grade=float(np.ptp(ground)),
                near=near,mid=mid,reach=reach)


def place(h,models,plan=places):
    names=list(models)
    sites=[]
    groups=[]
    records=[]
    centers=[]
    for name,lots in plan():
        first=len(sites)
        for kind,x,z,deg,scale in lots:
            c=math.cos(math.radians(deg))*scale
            s=math.sin(math.radians(deg))*scale
            x,z,c,s,scale=map(float,np.float32([x,z,c,s,scale]))
            chain=models[names[kind]]
            a=foundation(h,chain,x,z,c,s,scale,kind)
            a.update(id=len(sites),name=names[kind],cluster=name,kind=kind,
                     x=x,z=z,c=c,s=s,scale=scale)
            sites.append(a)
            bounds=box(np.array(a["low"]),np.array(a["high"]))
            records.append(struct.pack("<15fI",*bounds,x,z,a["base"],a["foot"],c,s,scale,
                                       a["near"]**2,a["mid"]**2,kind|(a["reach"]<<8)))
        group=sites[first:]
        lo=np.min([a["low"] for a in group],axis=0)
        hi=np.max([a["high"] for a in group],axis=0)
        bounds=box(lo,hi)
        centers.append(struct.pack("<6fHHf",*bounds,first,len(group),max(a["reach"] for a in group)**2))
        groups.append(dict(name=name,first=first,count=len(group),box=[float(v) for v in bounds]))
    assert {a["kind"] for a in sites}==set(range(len(names)))
    lows=np.array([a["low"] for a in sites])[:,[0,2]]
    highs=np.array([a["high"] for a in sites])[:,[0,2]]
    sep=np.maximum(lows[:,None]-highs[None,:],lows[None,:]-highs[:,None])
    gap=np.linalg.norm(np.maximum(sep,0),axis=-1)
    np.fill_diagonal(gap,np.inf)
    for i,j in zip(*np.where(np.triu(gap<=0,1))):
        print("overlap",i,j,sites[i]["cluster"],sites[i]["name"],sites[j]["name"],sep[i,j])
    assert gap.min()>0
    return b"".join(centers+records),groups,sites,float(gap.min())


def assemble():
    meshes,texture,audit=load_meshes()
    packed,sizes=pack_meshes(meshes)
    master=MAP/"gen/H2-32768.f32"
    h=np.memmap(master,'<f4','r',shape=(16385,16385))
    lots,groups,sites,gap=place(h,meshes)
    sizes.update(groups=len(groups),sites=len(sites))
    old=(MEDIA/"scene.bin").read_bytes()
    assert len(old)==869160+170*24
    actor=old[64:262208]+old[524352:854760]
    header=struct.pack("<16I",0x364c5648,1,len(sites),len(groups),*([0]*12))
    library=header+actor[:262144]+texture+actor[262144:]+bytes(8)+packed+lots
    sizes.update(bytes=len(library))
    asset=WORK/"assets"
    write(asset/"library.bin",library)
    write(asset/"world16.hpp",("// Generated sizes from the authenticated private inputs.\n"+
        "".join(f"constexpr U n16_{k}={v}u;\n" for k,v in sorted(sizes.items()))).encode())
    save_json(RESULTS/"models.json",audit)
    save_json(RESULTS/"world.json",dict(groups=groups,sites=sites,sizes=sizes,gap=gap,
        sources=dict(master=sha(master),scene=sha(MEDIA/"scene.bin")),
        pieces=dict(actor=len(actor),texture=len(texture),header=72,meshes=len(packed),placements=len(lots)),
        library=sha(asset/"library.bin"),declarations=sha(asset/"world16.hpp")))
    print(sizes,"gap",round(gap,2),sha(asset/"library.bin"))
    for key in ("grade","pivot","reach","near","mid"):
        print(key,np.round(np.percentile([a[key] for a in sites],[0,50,95,100]),2))
    print("deepest foot",max(a["base"]-a["foot"] for a in sites))


if __name__=="__main__":
    assemble()
