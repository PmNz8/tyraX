"""Write the frozen primary, deadline and static-frame plans for the regular candidate."""
import argparse,json,struct
from pathlib import Path
def main(a):
    a.out.mkdir(exist_ok=True,parents=True)
    def save(name,cases):(a.out/(name+".json")).write_text(json.dumps(cases,indent=2)+"\n")
    save("primary",[dict(name=f"{tag}-{i}",frames=n,route=r) for i in range(1,4)
        for tag,n,r in (("legacy",9780,1),("central",8220,0))])
    save("pace",[dict(name=f"pace-{v}-{i}",frames=1500,speed=v,paced=True) for i in range(1,4) for v in (20,40)])
    save("list-budget",[dict(name="D-list-10k",frames=2010,strip=0,cap=10000)])
    save("observer",[dict(name=name,frames=480,fixed=25,strip=1,mode=mode)
                     for name,mode in (("fixed-normal",1),("fixed-sync",2),("fixed-lean",7))])
    save("film",[dict(name="strip-GS-legacy",frames=1982,route=1,film=True),dict(name="strip-GS-central",frames=1698,route=0,film=True),
                 dict(name="strip-GS-survey",frames=1622,speed=120,profile=1,film=True)])
    save("diagnostics",[
        dict(name="rich-legacy",frames=2010,rich=1),dict(name="rich-central",frames=2010,route=0,rich=1),
        *[dict(name=f"rich-pace-{v}",frames=1500,paced=True,speed=v,rich=1) for v in (20,40)],
        *[dict(name=f"radius-{rad}",frames=2010,rich=1,profile=mode) for mode,rad in ((3,"256"),(4,"384"),(1,"512"),(2,"whole"))],
        *[dict(name=f"survey-{v}",frames=1920,speed=100+v,paced=True,rich=1,profile=1) for v in (20,40)]
    ])
    allvis=[]
    for name in ("OUT","EDGE","EDGE_COARSE","EDGE_VISIBLE","NEAR","NEAR_SURFACE","NEAR_CLIP","INSIDE","RIDGE","CORNER"):
        geo=json.loads((a.stage1/"visual/cases"/name/"ON/geometry.json").read_text())
        for strip in (0,1):
            for cull in (0,1):
                allvis.append(dict(name=f"{name}-{'strip' if strip else 'list'}-{'off' if cull else 'on'}",
                    frames=32,pose=0,profile=2,strip=strip,noCull=cull,frontier=1,
                    fixed=2+geo["splitMask"],poseWords=geo["poseBits"]))
    save("visual",allvis)
    bits=list(struct.unpack("<6I",struct.pack("<6f",0,60.4197998,0,-7.06358099,55.7250824,-5.2976861)))
    save("popping",[dict(name=tag,frames=32,pose=0,profile=0,strip=1,frontier=1,fixed=value,poseWords=bits)
                    for tag,value in (("POP-before",13),("POP-after",17))])
    near_bits=[int(x,16) for x in "c1800000 42941e42 c2330000 c17e147b 42921e42 c232eb85".split()]
    save("low-clip",[dict(name=f"R16_NEAR_CLIP-{rep}-{cull}",frames=32,pose=0,profile=2,
                          strip=strip,noCull=disable,frontier=1,fixed=3,poseWords=near_bits)
                     for strip,rep in ((0,"list"),(1,"strip")) for disable,cull in ((0,"on"),(1,"off"))])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--stage1",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);main(p.parse_args())

