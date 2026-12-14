"""Check static feet and sampled 8 m roots against the original and new 2 m surfaces."""
import argparse
from pathlib import Path
import numpy as np
from geometry22 import truncate32, UNIT


def feet(path):
    data=path.read_bytes()[33344:]
    mesh=np.frombuffer(data,"<u2",75*36,659184+139*16).reshape(-1,36)
    point=np.frombuffer(data,"<u4",6188,659184+139*16+75*72)
    axis=np.frombuffer(data,"<f4",1912,659184+139*16+75*72+6188*4)
    sites=np.frombuffer(data,"<f4",236*16,len(data)-236*64).reshape(-1,16)
    for site in sites:
        x,z,base,foot,c,s=site[6:12]
        family=int(site[15].view("u4")&255)
        for level in range(3):
            start,n=map(int,mesh[family*3+level,:2])
            p=point[start:start+n]
            p=p[axis[(p>>11)&1023]==0]
            a,b=axis[p>>21],axis[p&2047]
            yield (x-16384+a*c-b*s+16384,z-16384+b*c+a*s+16384,np.full(len(a),foot))


def plants(stream):
    # Candidate positions and authored elevation from the unmodified
    # environment extension at spawn, the forest, the village and the slope.
    data=np.memmap(stream,dtype="<u4",mode="r",offset=81920*7*2048,shape=(64,64,15*512))
    for cx,cz in [(19449,13324),(31291,7734),(19106,13137),(24164,7552)]:
        i,j=cx//512,cz//512
        words=data[j,i,7*512:].reshape(64,64)
        z,x=np.where(((words>>16)&31)!=0)
        y=(words[z,x]&65535)/64.
        x,z=x.astype("u4")+64*i,z.astype("u4")+64*j
        h=x*0x9e3779b1+z*0x8da6b343+0x9d8b27a1
        h=((h^(h>>16))*0x7feb352d).astype("u4")
        h=((h^(h>>15))*0x846ca68b).astype("u4")
        h^=h>>16
        def offset(k):
            return 1.09375+(k&31)*.1875
        yield x*8+offset(h),z*8+offset(h>>5),y


def check(points,source,kind):
    x,z,y=[np.concatenate(group).astype("f8") for group in zip(*points)]
    i,j=x.astype(int)//2,z.astype(int)//2
    a,b=x/2-i,z/2-j
    def surface(h):
        l,r,d,t=h
        return np.where(a+b<=1,l*(1-a-b)+r*a+d*b,t*(a+b-1)+d*(1-a)+r*(1-b))
    raw=np.array([source[j,i],source[j,i+1],source[j+1,i],source[j+1,i+1]],dtype="f8")
    orig=surface(raw)
    actual=surface(truncate32(np.floor(raw*(65535./2000.)+.5)*float(UNIT)))
    print(kind,len(x),"max delta mm",np.max(abs(orig-actual))*1000,
          "highest base minus native m",np.max(y-orig),np.max(y-actual))
    if kind=="feet":
        print("feet above original / new",int(sum(y>orig)),int(sum(y>actual)))
    assert np.max(abs(orig-actual))<.0154


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("area",type=Path)
    area=p.parse_args().area
    src=np.memmap(area/"reference.f32",mode="r",dtype="<f4",shape=(16385,16385))
    build=area/"build/Merlin"
    check(feet(build/"input.bin"),src,"feet")
    check(plants(build/"PAGES.BIN"),src,"plants")
