"""Version only the threshold columns. Never rewrite a supplied model or a measured input."""
import copy
import struct
import sys
from paths16 import *
from envelope16 import bound


def tuned(a):
    t=a["kind"]
    h=a["high"][1]-a["base"]
    focus={15:1.55,17:1.5,24:1.48,14:1.42,16:1.39,23:1.43,22:1.4,19:1.4}
    middle={9:1.55,16:1.65,14:1.5,24:1.55,13:1.4,12:1.45,17:1.4,20:1.4}
    first=round(a["near"]*focus.get(t,1.22))
    second=round(a["mid"]*middle.get(t,1.25))
    last=round(min(1700.,990.+47*h))
    return first,second,last


def lengths(site,variant):
    if variant in ("tuned","lanes","packed"):return tuned(site)
    if variant=="rich":
        return round(site["near"]*4/3),round(site["mid"]*4/3),site["reach"]
    assert variant=="default"
    return site["near"],site["mid"],site["reach"]


def corridors(world,raw):
    from world16 import places,place,load_meshes,np
    # Full camera boom plus room for wall and roof overhangs. Build bounds
    # include every authored tier and preserve the original approach routes.
    lanes=[(2,13324.25,19412,22550),(2,13420.25,19412,19770),(2,7488.,29400,32608),
           (0,21371.5,17252,17599),(0,17948,32100,32768),(0,9346,0,650)]
    def adjusted():
        sites=iter(world["sites"])
        for name,lots in places():
            shifted=[]
            for kind,x,z,angle,size in lots:
                a=next(sites);assert a["kind"]==kind and a["cluster"]==name
                p=[x,0,z]
                for axis,center,lower,upper in lanes:
                    if not lower<p[2-axis]<upper:continue
                    margin=11.4
                    if p[axis]>center:
                        p[axis]+=max(0.,center+margin-a["low"][axis])
                    else:
                        p[axis]-=max(0.,a["high"][axis]-center+margin)
                shifted.append((kind,p[0],p[2],angle,size))
            yield name,shifted
    h=np.memmap(MAP/"gen/H2-32768.f32","<f4","r",shape=(16385,16385))
    data,groups,sites,gap=place(h,load_meshes()[0],adjusted)
    assert len(data)==world["pieces"]["placements"]
    raw[-len(data):]=data
    world.update(groups=groups,sites=sites,gap=gap,lanes=lanes)
    print("minimum building gap",round(gap,2))
    for s in sites:
        for axis,center,lower,upper in lanes:
            if lower<s["x" if axis else "z"]<upper:
                assert max(s["low"][axis]-center,center-s["high"][axis])>11.39


def dictionary(world,raw):
    import numpy as np
    size=world["sizes"]
    start=659184+size["coords"]*16+size["meshes"]*72
    end=start+size["points"]*12
    bits=np.frombuffer(raw[start:end],"<u4").reshape(-1,3)
    vertical=np.unique(bits[:,1])
    keys=np.concatenate((vertical,np.setdiff1d(np.unique(bits),vertical)))
    assert len(vertical)<=1024 and len(keys)<=2048
    lookup={int(b):i for i,b in enumerate(keys)}
    x,y,z=np.array([lookup[int(b)] for b in bits.ravel()],"<u4").reshape(-1,3).T
    code=x<<21|y<<11|z
    recovered=keys[np.column_stack((code>>21,(code>>11)&1023,code&2047))]
    assert recovered.tobytes()==raw[start:end]
    packed=code.tobytes()+keys.tobytes()
    size.update(axis=len(keys))
    world["pieces"]["meshes"]+=len(packed)-(end-start)
    raw[start:end]=packed
    size["bytes"]=len(raw)
    dst=WORK/"assets/packed.hpp"
    write(dst,("// Generated sizes from the authenticated private inputs.\n"+
         "".join(f"constexpr U n16_{k}={v}u;\n" for k,v in sorted(size.items()))).encode())
    world.update(declarations=sha(dst),vertical=len(vertical),savedBytes=end-start-len(packed))
    print("shared floats",len(keys),"Y",len(vertical),"saved",world["savedBytes"])


def catalogue(variant,target):
    root=WORK/"assets"
    raw=bytearray((root/"library.bin").read_bytes())
    base=read_json(RESULTS/"world.json")
    assert hashlib.sha256(raw).hexdigest()==base["library"]
    world=copy.deepcopy(base)
    if variant in ("lanes","packed"):corridors(world,raw)
    if variant=="packed":dictionary(world,raw)
    sites=world["sites"]
    first=len(raw)-len(sites)*64
    for s in sites:
        j=first+64*s["id"]+52
        assert struct.unpack_from("<ffI",raw,j)==(s["near"]**2,s["mid"]**2,s["kind"]+(s["reach"]<<8))
        s["near"],s["mid"],s["reach"]=lengths(s,variant)
        struct.pack_into("<ffI",raw,j,s["near"]**2,s["mid"]**2,s["kind"]+(s["reach"]<<8))
    groups=world["groups"]
    for i,g in enumerate(groups):
        segment=sites[g["first"]:g["first"]+g["count"]]
        struct.pack_into("<f",raw,first-32*(len(groups)-i)+28,max(s["reach"] for s in segment)**2)
    world.update(variant=variant,library=hashlib.sha256(raw).hexdigest(),original=base["library"])
    for k in ("near","mid","reach"):
        print(k,min(s[k] for s in sites),max(s[k] for s in sites))
    closure=bound(int(target),world=world)
    closure.update(catalogue=variant)
    assert closure["closed"]
    save_json(RESULTS/"envelope16"/f"{variant}-{target}-catalogue.json",closure)
    path=root/(variant+".bin")
    if path.exists():assert path.read_bytes()==raw
    else:write(path,raw)
    save_json(RESULTS/"catalogues"/(variant+".json"),world)
    print(variant,sha(path))


if __name__=="__main__":
    for job in sys.argv[1:]:catalogue(*job.split(":"))
