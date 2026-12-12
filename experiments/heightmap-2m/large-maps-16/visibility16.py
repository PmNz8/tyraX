"""Compare ordinary colour, depth-coded GS coverage and independent occlusion checks."""
from collections import Counter,defaultdict
from media16 import *
from pixels16 import marker,sample
from transitions16 import pair
from rollup16 import series,plan
from foot16 import setup,intervenes,project,q


def within(eye,r,point):
    x,y,z=point
    u,v,d=project(r,x+16384,z+16384,y)
    return bool(d>0 and max(abs(u),abs(v))<220)


def hidden(arm,label,views,examples):
    """For a zero-pixel building, test sight lines to actual upper vertices and a facade."""
    _,_,_,_,_,mesh,_=setup(world_for(arm))
    sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
    root=RESULTS/arm/label
    _,_,rows=read(root)
    history=companion(root,rows,True)["history"]
    total=Counter();details=[]
    for rec in views[::max(1,len(views)//9)]:
        k=rec["k"];live=history[k];r=rows[k]
        seen={int(j) for j in rec["coverage"]}
        eye=np.array([r["x"]-16384.,r["eye"],r["z"]-16384.])
        if not live.keys()-seen:continue
        q.rebuild(sim,r,None)
        ground=sim.output[:,:,:3].astype(float)
        for site in sorted(live.keys()-seen):
            t=mesh[3*site+live[site]-1]
            verts=np.unique(t.reshape(-1,3),axis=0)
            top=verts[np.argsort(-verts[:,1])[:3]]
            centroid=np.mean(verts,axis=0)
            points=[p for p in (centroid,*top) if within(eye,r,p)]
            if len(points)<3:continue
            outcomes=[]
            for pt in points:
                if intervenes(ground,eye,pt):outcomes.append("ground")
                elif any(intervenes(mesh[3*j+lod-1],eye,pt) for j,lod in live.items() if j!=site):
                    outcomes.append("building")
                else:outcomes.append("open")
            tag=outcomes[0] if len(set(outcomes))==1 else "mixed"
            total[tag]+=1
            item=dict(k=k,label=label,site=site,checks=outcomes,
                      range=float(np.linalg.norm(centroid-eye)),category=tag)
            if len(examples[tag])<12:examples[tag].append(item)
            details.append(item)
    save_json(RESULTS/"rays16"/(label+".json"),details)
    return total


def far(arm,label,name,frame,out):
    base="CX"
    p=RESULTS/arm/label
    world=read_json(world_for(arm))
    g=next(g for g in world["groups"] if g["name"]=="Bell market")
    old=read(p)[2];other=read(RESULTS/base/label)[2]
    k=frame["k"]
    assert all(same(old[t],other[t]) for t in (k-1,k)),label
    source=frames(arm,label)
    target=frames(base,label)
    i=captures(p,old).index(k)
    coded=source[i];ordinary=target[i]
    y,x,ids=marker(coded)
    mask=np.zeros((448,448),dtype=bool)
    mask[y,x]=True
    delta=np.max(np.abs(ordinary[:,:,:3].astype(int)-coded[:,:,:3]),axis=2)
    changed=delta>0
    assert np.all(changed[mask]),label
    # The dragon renders after the village. Its translucent edges mix the two
    # colours. Do not assign those samples to an ID. Track single-step rounding
    # differences separately. Also preserve the small two-code residuals
    # at alpha 129 for separate inspection. Never turn residuals into IDs.
    extra=int(np.count_nonzero(changed&~mask))
    rounding=int(np.count_nonzero((delta==1)&~mask))
    mixed=int(np.count_nonzero((delta>1)&~mask&(coded[:,:,3]<128)))
    residual=(delta==2)&~mask&(coded[:,:,3]==129)&(ordinary[:,:,3]==129)
    two=int(np.count_nonzero(residual))
    assert extra==rounding+mixed+two,(label,extra,rounding,mixed,two)
    yy,xx=np.nonzero(residual)
    residualBox=[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())] if two else []
    if two:
        save_json(RESULTS/"mixed16"/(label+".json"),
            [dict(k=k,x=int(j),y=int(i),coded=coded[i,j].tolist(),normal=ordinary[i,j].tolist())
             for i,j in zip(yy,xx)])
    a=old[k]
    pos=[a["x"],a["eye"],a["z"]]
    dist=float(np.linalg.norm(np.array(g["box"][:3])-pos))
    row=frame["groups"].get(g["name"],{})
    prefix=f"odleglosc/{round(dist):04d}m"
    for side,tag in ((base,"C16"),(arm,"ID")):
        out.append(photo(side,label,i,prefix+f"-{tag}.png"))
    return dict(label=name,metres=dist,k=k,height=a["h"],objects=row.get("objects",0),
                submitted=row.get("emitted",0),pixels=row.get("pixels",0),otherChanges=extra,
                singleStep=rounding,twoSteps=two,twoStepBox=str(residualBox),translucent=mixed,
                codedPixels=len(ids),completeMaskOverlap=int(np.count_nonzero(changed&mask)),
                bounds=str(row.get("bounds","")))


def depth():
    examples=defaultdict(list)
    evidence=[];classes=Counter();distances=[];allphotos=[];rows=[]
    for _,a,l in plan(("depth",)):
        if a!="idC":continue
        name=l.split("-")[0]
        rep=sample(a,l)
        views=rep["frames"]
        if name.startswith("far"):
            distances.append(far(a,l,name,views[-1],allphotos))
        else:
            classes.update(hidden(a,l,views,examples))
        for v in views:
            rows.append(dict(name=name,k=v["k"],submitted=v["submitted"],visible=v["seen"],pixels=v["pixels"],
                blendedExcluded=v["blendedExcluded"],
                triangles=v["total"],trianglesOnZeroPixelBuildings=v["hiddenTriangles"],
                **{f"sent{i}":v["submittedByLOD"][i] for i in range(3)},
                **{f"visible{i}":v["visibleByLOD"][i] for i in range(3)},
                clusters=sum(g["pixels"]>0 for g in v["groups"].values()),
                clustersOver50=sum(g["pixels"]>=50 for g in v["groups"].values())))
        evidence.append(dict(name=name,frames=len(views),**{key:rep["summary"][key] for key in rep["summary"]}))
        print(name,len(views),round(rep["summary"]["seen"]["mean"],2),round(rep["summary"]["submitted"]["mean"],2),flush=True)
    save_json(RESULTS/"visibility16.json",dict(summary=evidence,occlusion=classes,examples=examples,images=allphotos))
    series(RESULTS/"depth16.csv",rows)
    series(RESULTS/"range16.csv",sorted(distances,key=lambda d:d["metres"]))


def changes():
    totals=defaultdict(list);photos=[];rows=[];matches=[]
    for _,a,l in plan(("switch",)):
        if a!="switchC":continue
        rep=pair("switchOld",a,l)
        prior,current=(read(RESULTS/b/l)[2] for b in ("switchOld",a))
        skipped=[]
        for e in rep["events"]:
            k=e["k"]
            if not (k>0 and all(same(prior[j],current[j]) for j in (k-1,k))):
                skipped.append(k)
                continue
            totals[e["kind"]].append((l,e))
            rows.append(dict(label=l,**e))
        matches.append(dict(label=l,before=rep["old"],after=rep["new"],
                            unpaired=rep["unpaired"],different=rep["mismatch"],
                            unmatchedPair=skipped,accepted=len(rep["events"])-len(skipped)))
    assert rows and sum(d["accepted"] for d in matches)==len(rows)
    result={}
    for cat,items in totals.items():
        worst=max(items,key=lambda q:q[1]["strong"])
        label,v=worst
        for arm,key in (("switchOld","prior"),("switchC","current")):
            photos.append(photo(arm,label,v[key],f"przejscia/{cat}-{key}.png"))
        result[cat]=dict(n=len(items),strong=dist([r[1]["strong"] for r in items]),
                         changed=dist([r[1]["pixels"] for r in items]),worst=worst)
    overall=dict(n=len(rows),strong=dist([r["strong"] for r in rows]),
                 changed=dist([r["pixels"] for r in rows]))
    save_json(RESULTS/"contrast16.json",dict(classes=result,photos=photos,aligned=matches,overall=overall))
    print("Two-frame matches",overall,flush=True)
    series(RESULTS/"switch16.csv",rows)


if __name__=="__main__":
    for job in sys.argv[1:]:
        {"depth":depth,"changes":changes}[job]()
