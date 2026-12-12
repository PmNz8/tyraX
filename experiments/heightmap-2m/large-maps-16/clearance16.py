"""Conservative actor and eye clearance from every level at every recorded position."""
from rollup16 import *
from foot16 import setup


def run():
    world=world_for("C16")
    _,_,_,_,_,mesh,scene=setup(world)
    sites=scene["sites"]
    xyz=np.fromfile(MEDIA/"scene.bin","<f4",count=90*287*3,offset=64+524288).reshape(90,287,3).astype(float)
    radius=float(np.linalg.norm(xyz,axis=2).max())
    # Frame interpolation and crossfades are convex combinations. Both rotations
    # preserve length. Include a separate 3 cm FP allowance on the actor sphere.
    padding=.03
    # Use the joint decoded bounds with the runtime's own 3 cm box allowance.
    boxes=np.array([[s["low"],s["high"]] for s in sites])
    centre=boxes.mean(1).astype("<f4").astype(float)
    half=(.5*(boxes[:,1]-boxes[:,0])+.03).astype("<f4").astype(float)
    for i,triangles in enumerate(mesh):
        points=triangles.reshape(-1,3)+[16384,0,16384]
        assert np.all(np.abs(points-centre[i//3])<=half[i//3]),i
    records=[]
    for group,a,l in jobs(TIMED,True):
        if a not in ("C16","CX","tripC","returnC") or not l.endswith("_1_3"):continue
        assert world_for(a)==world
        m,_,rr=read(RESULTS/a/l)
        live=[r for r in rr[m["prepare"]:] if not r["screen"]&1]
        if not live:continue
        result=dict(arm=a,label=l,frames=len(live),sites=len(sites))
        for name,keys,limit in (("actor",("px","actorY","pz"),radius+padding),("eye",("x","eye","z"),padding)):
            nearest,at,site=1.e30,-1,-1
            near=0
            points=np.asarray([[r[k] for k in keys] for r in live])
            for start in range(0,len(points),384):
                p=points[start:start+384]
                dx=np.maximum(0.,np.abs(centre[None,:,:]-p[:,None,:])-half[None,:,:])
                distance=np.einsum("ijk,ijk->ij",dx,dx)
                i,j=np.unravel_index(distance.argmin(),distance.shape)
                near+=int(np.sum(distance<=limit*limit))
                d=float(np.sqrt(distance[i,j]))
                if d<nearest:nearest,at,site=d,live[start+i]["k"],int(j)
            result.update({name+"Distance":nearest,name+"Margin":nearest-limit,
                name+"K":at,name+"Site":site,name+"NotExcluded":near})
        records.append(result)
    count=sum(d["frames"] for d in records)
    assert count==read_json(RESULTS/"strata16.json")["C16-full/visible"]["n"]
    stats=dict(visible=count,actorRadius=radius,allowance=padding,boxPadding=.03,
               actorChecks=count*len(sites),eyeChecks=count*len(sites),meshes=len(mesh))
    for name in ("actor","eye"):
        stats[name+"Nearest"]=min(records,key=lambda e:e[name+"Margin"])
        stats[name+"NotExcluded"]=sum(p[name+"NotExcluded"] for p in records)
    series(RESULTS/"clearance16.csv",records)
    save_json(RESULTS/"clearance16.json",stats)
    print(stats,flush=True)


if __name__=="__main__":run()
