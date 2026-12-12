"""Replay frustum, tier and hysteresis decisions independently from measured poses."""
from rollup16 import *

VERSION=2


def boxes(world):
    sites=world["sites"]
    groups=world["groups"]
    lo,hi=(np.asarray([s[k] for s in sites]) for k in ("low","high"))
    # Reconstruct the stored float bounds from doubles before doing the tests in FP64.
    objects=np.column_stack(((lo+hi)*.5,(hi-lo)*.5+.03))
    combined=np.vstack(([g["box"] for g in groups],objects)).astype("<f4").astype(float)
    tiers=np.asarray([[s[k] for k in ("near","mid","reach")] for s in sites])
    indices=np.repeat(np.arange(len(groups)),[g["count"] for g in groups])
    extent=np.asarray([max(tiers[indices==i,2]) for i in range(len(groups))])
    return combined,tiers,indices,extent


def planes(camera):
    a,b=np.radians(camera[:,3:5]).T
    # Cartesian camera basis. Each side is expressed through the view vector.
    ca,sa,cb,sb=np.cos(a),np.sin(a),np.cos(b),np.sin(b)
    aim=np.column_stack([cb*ca,-sb,cb*sa])/np.sqrt(3.)
    up=np.column_stack([sb*ca,cb,sb*sa])
    side=np.column_stack([-sa,np.zeros_like(a),ca])
    return [aim+v for v in (up,-up,side,-side)]


def distances(camera,bounds):
    xyz=camera[:,:3]
    centre,h=bounds[:,:3],bounds[:,3:]
    offset=np.maximum(0.,np.abs(centre[None,:,:]-xyz[:,None,:])-h)
    d=np.sqrt(np.sum(offset**2,axis=2))
    clearance=np.minimum.reduce([(plane@centre.T+np.abs(plane)@h.T)-(plane*xyz).sum(axis=1)[:,None]+.125
                                for plane in planes(camera)])
    return d,clearance


def evaluate(arm,label,rounded=False):
    folder=RESULTS/arm/label
    cache=RESULTS/("rounded16" if rounded else "continuity16")/arm/(label+".json")
    sources=[sha(folder/k) for k in ("H6.bin.gz","H16.bin.gz")]
    if cache.exists():
        prior=read_json(cache)
        if prior["version"]==VERSION and sources==prior["sources"]:return prior
    assert (world_for(arm)).stem=="anchored"
    b,t,groups,extent=boxes(read_json(world_for(arm)))
    g=len(extent)
    meta,_,rr=read(folder)
    got=companion(folder,rr,True)
    history=got["history"]
    assert got["trial"]==0
    camera=np.asarray([[r[k] for k in ("x","eye","z","yaw","pitch")] for r in rr])
    if rounded:camera[:,:3]=camera[:,:3].astype("<f4")
    active=np.array([r["k"]>=meta["prepare"] and not r["screen"]&1 for r in rr])
    counts=Counter(frames=len(rr),live=int(active.sum()))
    recorded=np.zeros((len(rr),len(t)),dtype="u1")
    for k,p in enumerate(history):
        if p:recorded[k,list(p.keys())]=list(p.values())
    held=np.all(camera[1:]==camera[:-1],axis=1)&active[1:]&active[:-1]
    same=np.all(recorded[1:]==recorded[:-1],axis=1)
    counts["held"]=int(held.sum());counts["heldChanges"]=int((held&~same).sum())
    counts["heldWithBuildings"]=int((held&recorded[1:].any(axis=1)).sum())
    counts["submitted"]=int(np.count_nonzero(recorded))
    # Count one-update reversals separately from leaving the FOV.
    reverse=(recorded[2:]==recorded[:-2])&(recorded[2:]!=recorded[1:-1])
    reverse&=(active[:-2]&active[1:-1]&active[2:])[:,None]
    counts["tierABA"]=int(np.count_nonzero(reverse&(recorded[2:]>0)&(recorded[1:-1]>0)))
    counts["onOffABA"]=int(reverse.sum())-counts["tierABA"]
    counts["switches"]=len(got["switches"])
    counts["skipped"]=sum(abs(a-z)>1 for k,j,a,z in got["switches"])
    counts["siteChecks"]=len(rr)*len(t)
    counts["groupChecks"]=len(rr)*g
    counts["beyond1cm"]=0
    prev=np.zeros(len(t),dtype="u1")
    examples=[]
    for start in range(0,len(rr),400):
        cam=camera[start:start+400]
        d,p=distances(cam,b)
        accepted=(p[:,:g]>=0)&(d[:,:g]<=extent*np.sqrt(1.103))
        selected=np.zeros((len(cam),len(t)),dtype="u1")
        for i,k in enumerate(range(start,start+len(cam))):
            near,mid,far=t.T
            dist=d[i,g:]
            lod=np.select([dist<=near*np.where(prev==1,1.10,1.),
                           dist<=mid*np.where((prev>0)&(prev<=2),1.10,1.),
                           dist<=far*np.where(prev>0,1.05,1.)],[1,2,3],0)
            visit=accepted[i,groups]
            prev=np.where(visit,lod,prev)
            selected[i]=np.where(visit&(p[i,g:]>=0),prev,0)
        mismatch=selected!=recorded[start:start+len(cam)]
        counts["disagreements"]+=int(mismatch.sum())
        counts["differentFrames"]+=int(np.any(mismatch,axis=1).sum())
        counts["groupCountDifferences"]+=int(np.count_nonzero(accepted.sum(axis=1)!=[r["groups"] for r in rr[start:start+len(cam)]]))
        for i,j in zip(*np.nonzero(mismatch)):
            k=start+int(i);z=g+int(j);group=int(groups[j])
            delta=min(abs(p[i,z]),abs(p[i,group]),abs(d[i,group]-extent[group]*np.sqrt(1.103)),
                      np.abs(t[j]-d[i,z]).min(),np.abs(t[j]*[1.10,1.10,1.05]-d[i,z]).min())
            if delta>.01:counts["beyond1cm"]+=1
            if len(examples)<40:examples.append(dict(k=k,site=int(j),ee=int(recorded[k,j]),host=int(selected[i,j]),
                     distance=float(d[i,z]),closestBoundary=float(delta)))
    record=dict(arm=arm,label=label,rounded=rounded,version=VERSION,sources=sources,stats=counts,examples=examples)
    save_json(cache,record)
    print(arm,label,len(rr),counts["submitted"],counts["disagreements"],counts["tierABA"],counts["onOffABA"],flush=True)
    return record


def check(strict):
    rows=[];totals=Counter();examples=[];roundedTotals=Counter();exceptions=[]
    for g,a,l in jobs(TIMED,strict):
        if a not in ("C16","CX","tripC","returnC") or not l.endswith("_1_3"):continue
        info=evaluate(a,l)
        angle=evaluate(a,l,True)
        rows.append(dict(group=g,arm=a,label=l,**info["stats"],
             roundedDifferences=angle["stats"]["disagreements"],roundedBeyond1cm=angle["stats"]["beyond1cm"]))
        roundedTotals.update(angle["stats"])
        if angle["examples"]:exceptions.append(angle)
        totals.update(info["stats"])
        if info["examples"]:examples.append(info)
    series(RESULTS/"continuity16.csv",rows)
    save_json(RESULTS/"continuity16.json",dict(version=VERSION,cases=len(rows),sums=totals,exceptions=examples,
        rounded=roundedTotals,roundedExceptions=exceptions))
    print("Combined",len(rows),totals,"rounded",roundedTotals,flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job in ("partial","final"):check(job=="final")
        else:evaluate(*job.split(":"))
