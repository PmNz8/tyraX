"""Check the larger subpixel correction using every hit of a 144-square image at the same world XZ."""
from lab15 import *
from motion12 import project
from support10 import sample
from quality7 import q

def evaluate(arm,label,mode="dense",steps=None):
    _,_,rows=read(RESULTS/arm/label);sim=q.host(base.lab.SRC,base.lab.HOST)
    size=48 if mode=="wide" else 144
    visible={r["k"] for i,r in enumerate(rows) if i and not (r["screen"]&1 or rows[i-1]["screen"]&1 or r["jump"])}
    keys=set(steps)&visible if steps is not None else (set(range(134,157))|set(range(169,201)) if mode=="dense" else visible)
    slots={};previous=None;out=[]
    for r in rows:
        k=r["k"]
        if r["done"]!=NONE:slots[r["slot"]]=q.triple(r["done"])
        if k not in keys and k+1 not in keys:continue
        sim.media.cache=set(slots.values());q.rebuild(sim,r,None);current=sim.draw
        if k in keys:
            pose=tuple(r[j] for j in "x z eye h yaw pitch vx vz".split())+("",)
            _,_,img=sim.obs.assess(current,pose,4096,sim.domain,sim.media.cache,size)
            valid=(img["hit"]&img["shown"]&(img["reference"]<=800)).ravel()
            pos=sim.obs.last[0].reshape(size*size,-1)[valid,4:6]
            keep=(pos>=0).all(axis=1)&(pos<32768).all(axis=1)
            x,z=pos[keep].T
            if not len(x):
                previous=current.copy();continue
            before=sample(previous,x,z);after=sample(current,x,z)
            u0,v0,_=project(r,x,z,before);u1,v1,_=project(r,x,z,after)
            pix=np.hypot(u1-u0,v1-v0)
            j=int(pix.argmax())
            out.append(dict(k=k,n=len(x),maxPixels=float(pix[j]),overPixel=int((pix>1).sum()),over2px=int((pix>2).sum()),
                            maxHeight=float(abs(after-before).max()),worst=[float(x[j]),float(z[j]),float(before[j]),float(after[j])],
                            distance=float(img["reference"].ravel()[valid][keep][j]),kept=r["kept"],pressure=r["pressure"]))
        previous=current.copy()
    save(RESULTS/("motion-"+mode+"15")/arm/(label+".json"),out)
    if out: print(arm,label,mode,sum(r["overPixel"] for r in out),max(r["maxPixels"] for r in out),flush=True)
    return out
if __name__=="__main__":
    for job in sys.argv[1:]:evaluate(*job.split(":"))
