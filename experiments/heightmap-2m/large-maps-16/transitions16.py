"""Measure a real model switch at the same camera, pose and active terrain cut."""
from pixels16 import *


def exposures(arm,label):
    root=RESULTS/arm/label
    _,_,rows=read(root)
    history=companion(root,rows,True)["history"]
    times=captures(root,rows)
    shots=frames(arm,label)
    assert len(shots)==len(times)
    return {k:(rows[k],history[k],i,frame) for i,(k,frame) in enumerate(zip(times,shots))}


def pair(a,b,label):
    assert world_for(a)==world_for(b)
    sites=read_json(world_for(a))["sites"]
    old=exposures(a,label)
    new=exposures(b,label)
    events=[]
    miss=Counter()
    for k in sorted(set(old)&set(new)):
        r,before,i,x=old[k]
        other,after,j,y=new[k]
        if any(r[s]!=other[s] for s in ("x","z","eye","yaw","pitch","h","px","pz","actorY","sample","phase","heading","clip")):
            miss["cameraOrActor"]+=1
            continue
        if not np.array_equal(r["active"],other["active"]) or r["tri"]!=other["tri"]:
            miss["terrain"]+=1
            continue
        ids=[t for t in sorted(before.keys()|after.keys()) if before.get(t)!=after.get(t)]
        assert ids
        changes=[[t,before.get(t,0)-1,after.get(t,0)-1] for t in ids]
        levels=sorted({tuple(v[1:]) for v in changes})
        err=np.abs(x[:,:,:3].astype(np.int16)-y[:,:,:3]).max(axis=-1)
        v,u=np.nonzero(err)
        rect=[int(u.min()),int(v.min()),int(u.max()),int(v.max())] if len(u) else None
        ranges=[]
        for t in ids:
            site=sites[t]
            pos=np.array([r["x"],r["eye"],r["z"]])
            delta=np.maximum(0,np.maximum(site["low"]-pos,pos-site["high"]))
            ranges.append(round(float(np.linalg.norm(delta)),3))
        category="multi"
        if len(levels)==1:
            low,high=sorted(levels[0])
            category="edge" if low<0 else f"{low}to{high}"
        events.append(dict(k=k,prior=i,current=j,sites=changes,distance=ranges,kind=category,
                           pixels=len(u),strong=int((err>=32).sum()),box=rect,maxError=int(err.max())))
    summary={}
    for cat in ("all","0to1","1to2","edge","multi"):
        part=[e for e in events if cat=="all" or e["kind"]==cat]
        if not part:continue
        summary[cat]=dict(n=len(part),pixels=dist([e["pixels"] for e in part]),
                          strong=dist([e["strong"] for e in part]),top=max(part,key=lambda e:e["strong"]))
    data=dict(armA=a,armB=b,label=label,events=events,summary=summary,
              old=len(old),new=len(new),mismatch=dict(miss),unpaired=sorted(set(old)^set(new)))
    save_json(RESULTS/"transitions16"/b/(label+".json"),data)
    print(label,len(old),len(new),len(events),miss,
          {k:(v["n"],round(v["strong"]["mean"],1),v["strong"]["peak"],v["pixels"]["peak"]) for k,v in summary.items()})
    return data


if __name__=="__main__":
    a,b,*labels=sys.argv[1:]
    if not labels:labels=[p.parent.name for p in (RESULTS/a).glob("*/H16.bin.gz")]
    for label in labels:
        if (RESULTS/b/label/"H16.bin.gz").exists():pair(a,b,label)
