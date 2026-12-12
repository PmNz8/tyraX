"""Check the foundations and chase sight lines on the independently rebuilt output."""
import ctypes
import functools
import subprocess
from stats16 import *
from assets16 import load_meshes
from quality7 import q
from motion12 import project


@functools.lru_cache(maxsize=1)
def setup(world_path):
    path=WORK/"foot16.dll"
    src=D/"foot16.cpp"
    if not path.exists() or path.stat().st_mtime<src.stat().st_mtime:
        subprocess.run(["g++","-std=c++17","-ffp-contract=off","-O3","-shared","-static-libgcc",
                        "-static-libstdc++",src,"-o",path],check=True)
    lib=ctypes.CDLL(str(path))
    ptr=ctypes.c_void_p
    lib.support16.argtypes=[ptr,ctypes.c_int,ptr,ptr,ptr,ctypes.c_int,ptr]
    lib.support16.restype=None
    meshes=list(load_meshes()[0].values())
    world=read_json(world_path)
    points=[];offsets=[0];triangles=[]
    for site in world["sites"]:
        for geom in meshes[site["kind"]]:
            x,y,z=geom[:,:3].T
            xx=np.float32(site["x"]-16384)+site["c"]*x-site["s"]*z
            zz=np.float32(site["z"]-16384)+site["c"]*z+site["s"]*x
            yy=np.where(y==0,site["foot"],site["base"]+site["scale"]*y)
            g=np.column_stack((xx,yy,zz)).astype("<f4")
            triangles.append(g.reshape(-1,3,3).astype(float))
            below=g[y==0]
            assert len(below)
            # Sample base vertices and the midpoint of every actual bottom edge.
            h=g.reshape(-1,3,3)
            other=np.roll(h,1,axis=1)
            both=(h[:,:,1]==np.float32(site["foot"]))&(other[:,:,1]==np.float32(site["foot"]))
            mid=(h[both]+other[both])*.5
            points.extend(np.unique(np.vstack((below,mid)),axis=0))
            offsets.append(len(points))
    xyz=np.ascontiguousarray(points,dtype="<f4")
    offsets=np.ascontiguousarray(offsets,dtype="<i4")
    lows=np.array([s["low"] for s in world["sites"]])
    highs=np.array([s["high"] for s in world["sites"]])
    return lib,xyz,offsets,lows,highs,triangles,world


def intervenes(tris,origin,end):
    delta=end-origin
    a=tris[:,0];u=tris[:,1]-a;v=tris[:,2]-a
    w=np.cross(delta,v);s=origin-a;t=np.cross(s,u)
    dot=lambda a,b:np.sum(a*b,axis=1)
    det=dot(w,u)
    with np.errstate(divide="ignore",invalid="ignore"):
        b,c,k=dot(w,s)/det,dot(t,delta)/det,dot(t,v)/det
    return np.any((b>=0)&(c>=0)&(b+c<=1)&(k>.001)&(k<1))


def inspect(arm,label,step=1):
    lib,xyz,offsets,lows,highs,triangles,world=setup(world_for(arm))
    answers=np.empty(len(xyz),dtype="<f8")
    sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
    root=RESULTS/arm/label
    _,_,rows=read(root)
    side=companion(root,rows,True)
    rec=dict(step=step,cuts=0,poses=0,probes=0,intersections=0,exposed=0,misses=0,
             largest=-1e6,site=None,k=None,blocked=[],switches=0,outside=[],peakSubmitted=0,
             partial=[],inFrameMisses=0,terrainOccluded=0,unresolved=0,missExamples=[],schema=3)
    change={e[0] for e in side["switches"]}
    coverage=[set(),set(),set()]
    peaks={};seen=set();revisit=0;previous=set()
    for r,live in zip(rows,side["history"]):
        k=r["k"]
        if r["screen"]&1 or not live:continue
        origin=np.asarray([r["x"],r["eye"],r["z"]])
        target=np.asarray([r["px"],r["actorY"]+.9,r["pz"]])
        lo=np.minimum(origin,target);hi=np.maximum(origin,target)
        rec["poses"]+=1
        rec["peakSubmitted"]=max(rec["peakSubmitted"],len(live))
        for j in np.flatnonzero(((lo<=highs)&(hi>=lows)).all(axis=1)):
            if j in live:
                idx=3*j+live[j]-1
                if intervenes(triangles[idx],origin-[16384,0,16384],target-[16384,0,16384]):
                    rec["blocked"].append([k,int(j)])
        revisit+=len((seen&live.keys())-previous)
        previous=set(live);seen.update(live)
        if "active" not in r or (k%step and k not in change):continue
        rec["cuts"]+=1
        if k in change:rec["switches"]+=1
        q.rebuild(sim,r,None)
        assert sim.output.flags.c_contiguous
        ids=np.asarray([3*j+live[j]-1 for j in live],dtype="<i4")
        lib.support16(sim.output.ctypes.data,len(sim.output),xyz.ctypes.data,
                      offsets.ctypes.data,ids.ctypes.data,len(ids),answers.ctypes.data)
        for obj in ids.tolist():
            j,tier=divmod(obj,3)
            a,b=offsets[obj:obj+2].tolist()
            ground=answers[a:b]
            valid=ground>-1e5
            rec["probes"]+=b-a
            rec["intersections"]+=int(valid.sum())
            rec["misses"]+=int((~valid).sum())
            if not valid.all():
                x,y,z=xyz[a:b][~valid].astype(float).T
                u,v,depth=project(r,x+16384.,z+16384.,y)
                interior=(depth>0)&(np.abs(u)<224)&(np.abs(v)<224)
                rec["inFrameMisses"]+=int(interior.sum())
                # The vertical support may be clipped while the foot is hidden
                # by closer terrain. Check a segment to the eye on actual XYZs.
                if interior.any():
                    eye=origin-[16384,0,16384]
                    tris=sim.output[:,:,:3].astype(float)
                    for n in np.flatnonzero(interior):
                        if intervenes(tris,eye,np.array([x[n],y[n],z[n]])):
                            rec["terrainOccluded"]+=1
                        else:
                            rec["unresolved"]+=1
                            if len(rec["missExamples"])<20:
                                rec["missExamples"].append([k,j,tier,float(u[n]),float(v[n]),float(depth[n])])
            if not valid.any():continue
            coverage[tier].add(j)
            # Every tested vertex in this span has one immutable foundation Y.
            gap=float(xyz[a,1]-ground[valid].min())
            if gap>.003:
                rec["exposed"]+=1
                if len(rec["partial"])<60:rec["partial"].append([k,j,tier,gap])
                peaks[j]=max(peaks.get(j,0),gap)
            if gap>rec["largest"]:rec.update(largest=gap,site=j,k=k)
    rec.update(returnVisits=revisit,unique=len(seen),checkedSites=[sorted(s) for s in coverage],maxBySite=peaks)
    if not rec["intersections"]:rec["largest"]=None
    assert rec["probes"]==rec["intersections"]+rec["misses"]
    assert rec["inFrameMisses"]==rec["terrainOccluded"]+rec["unresolved"]
    save_json(RESULTS/"foot16"/arm/(label+".json"),rec)
    print(arm,label,rec["cuts"],rec["intersections"],rec["misses"],"max",None if rec["largest"] is None else round(rec["largest"],4),
          "exposed",rec["exposed"],"blocked",len(rec["blocked"]),"inFrameMisses",rec["inFrameMisses"],"unresolved",rec["unresolved"],flush=True)
    return rec


if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,*labels=job.split(":")
        if not labels:labels=[p.parent.name for p in (RESULTS/arm).glob("*/H16.bin.gz")]
        for label in labels:inspect(arm,label,int(os.environ.get("H16_STEP","1")))
