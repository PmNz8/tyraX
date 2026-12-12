"""Build a static floor from each family's joint support polygon at every terrain step."""
from world16 import *
from envelope16 import bound

# Design-time alternatives screened by siting16.py. Keep the hero approach,
# landing, camera reveal, market, castle and southern lane where they were.
SHIFT={"Lookout":(-32,0),"West":(-80,56),"Wind":(24,-64),"Tanners":(0,40),
       "Far gate":(0,72),"Spire":(0,12),"High pass":(-24,52),"Ridge":(44,4),
       "East mills":(-40,12),"East tower":(-4,-24),"North":(-36,48),
       "Plains":(92,52),"Gate":(92,16)}
STEPS=(2,4,8,16,32,64,128)


def polygon(vertices):
    def chain(points):
        answer=[]
        for x,z in points:
            while len(answer)>1:
                a,b=answer[-2];c,d=answer[-1]
                if (c-a)*(z-b)>(d-b)*(x-a):break
                answer.pop()
            answer.append((x,z))
        return answer[:-1]
    ordered=sorted(set(map(tuple,vertices)))
    hull=np.array(chain(ordered)+chain(reversed(ordered)),dtype=float)
    assert len(hull)>=3
    return hull


def lattice(h,ring,d):
    # The terrain is affine in each triangle. A minimum inside the support
    # polygon occurs at a corner, an included lattice vertex or the crossing
    # of a polygon edge with a grid line or the anti-diagonal.
    probes=list(ring)
    lo=np.floor(ring.min(axis=0)/d).astype(int)
    hi=np.ceil(ring.max(axis=0)/d).astype(int)
    x,z=np.meshgrid(np.arange(lo[0],hi[0]+1)*d,np.arange(lo[1],hi[1]+1)*d)
    inside=np.ones_like(x,dtype=bool)
    for p,q in zip(ring,np.roll(ring,-1,axis=0)):
        v=q-p
        inside&=v[0]*(z-p[1])>=v[1]*(x-p[0])
        for a,b in ((0,1),(1,0),(1,1)):
            u=p[0]*a+p[1]*b
            w=v[0]*a+v[1]*b
            if abs(w)<1e-10:continue
            for i in range(math.ceil(min(u,u+w)/d),math.floor(max(u,u+w)/d)+1):
                probes.append(p+v*((i*d-u)/w))
    probes.extend(zip(x[inside],z[inside]))
    heights=surface(h,*np.array(probes).T,d)
    return float(heights.min()),float(heights.max())


def anchor(a,chain,h):
    dx,dz=SHIFT.get(a["cluster"],(0,0))
    x,z=float(np.float32(a["x"]+dx)),float(np.float32(a["z"]+dz))
    c,s,scale=a["c"],a["s"],a["scale"]
    # Preserve the pivot and size rules. Selection thresholds and XY scale
    # still refer to the authored meshes, not the length of the buried skirt.
    near,mid,reach=a["near"],a["mid"],a["reach"]
    data=foundation(h,chain,x,z,c,s,scale,a["kind"])
    a.update(data)
    a.update(x=x,z=z,near=near,mid=mid,reach=reach)
    points=np.vstack([m[m[:,1]==0,:3] for m in chain]).astype(np.float32)
    xx=np.float32(x-16384)+np.float32(c)*points[:,0]-np.float32(s)*points[:,2]
    zz=np.float32(z-16384)+np.float32(c)*points[:,2]+np.float32(s)*points[:,0]
    ring=polygon(np.column_stack((xx,zz)).astype(float)+16384.)
    envelope=[lattice(h,ring,d) for d in STEPS]
    a["minima"]=[v[0] for v in envelope]
    a["maxima"]=[v[1] for v in envelope]
    a["foot"]=min(a["foot"],min(a["minima"])-.22)
    a["low"][1]=a["foot"]
    assert a["foot"]+.2199<=min(a["minima"])
    return a


def build(limit=3584):
    models=load_meshes()[0]
    h=np.memmap(MAP/"gen/H2-32768.f32","<f4","r",shape=(16385,16385))
    world=read_json(RESULTS/"catalogues/packed.json")
    raw=bytearray((WORK/"assets/packed.bin").read_bytes())
    original=hashlib.sha256(raw).hexdigest()
    assert original==world["library"]
    sites=world["sites"];groups=world["groups"]
    first=len(raw)-len(sites)*64
    for i,a in enumerate(sites):
        assert a["id"]==i
        anchor(a,models[a["name"]],h)
        bounds=box(np.array(a["low"]),np.array(a["high"]))
        struct.pack_into("<10f",raw,first+64*i,*bounds,a["x"],a["z"],a["base"],a["foot"])
        for axis,center,lower,upper in world["lanes"]:
            if a["high"][2-axis]>lower and a["low"][2-axis]<upper:
                assert a["low"][axis]>center+11.39 or a["high"][axis]<center-11.39,(i,a["name"])
    for i,g in enumerate(groups):
        segment=sites[g["first"]:g["first"]+g["count"]]
        lo=np.min([a["low"] for a in segment],axis=0)
        hi=np.max([a["high"] for a in segment],axis=0)
        g["box"]=[float(v) for v in box(lo,hi)]
        struct.pack_into("<6f",raw,first-32*(len(groups)-i),*g["box"])
    lows=np.array([a["low"] for a in sites])[:,[0,2]]
    highs=np.array([a["high"] for a in sites])[:,[0,2]]
    sep=np.maximum(lows[:,None]-highs[None,:],lows[None,:]-highs[:,None])
    gap=np.linalg.norm(np.maximum(sep,0),axis=-1)
    np.fill_diagonal(gap,np.inf)
    assert gap.min()>4
    world.update(variant="anchored",packed=original,library=hashlib.sha256(raw).hexdigest(),
                 shifts=SHIFT,gap=float(gap.min()),levels=STEPS)
    print("Gap",world["gap"],"max grade",max(a["grade"] for a in sites),"max depth",max(a["base"]-a["foot"] for a in sites))
    closure=bound(limit,world=world)
    assert closure["closed"]
    closure.update(catalogue="anchored")
    save_json(RESULTS/"envelope16"/f"anchored-{limit}-catalogue.json",closure)
    path=WORK/"assets/anchored.bin"
    if path.exists():assert path.read_bytes()==raw
    else:write(path,raw)
    save_json(RESULTS/"catalogues/anchored.json",world)
    print("Anchored",sha(path))


if __name__=="__main__":build()
