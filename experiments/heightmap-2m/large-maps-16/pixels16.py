"""Attribute visible GS pixels to the submissions that survive clipping and depth."""
from compare16 import *
from collections import Counter


def marker(frame,quality=None):
    # The GS retains the real depth, queues, UV path and dither. IDs are encoded
    # at the middle of separated bins to tolerate two steps of channel variation.
    # A later dragon fragment can blend a marker and retain a high blue
    # value. Its alpha is not the opaque village alpha. Exclude every such
    # sample, even if it would otherwise decode to an active building.
    r,g,b,alpha=frame.transpose(2,0,1)
    blue=(b>=248)&(g<132)
    if quality is not None:
        quality["blendedExcluded"]=int(np.count_nonzero(blue&(alpha<128)))
    y,x=np.nonzero(blue&(alpha>=128))
    # Normalize residual interpolation/modulation loss to the known blue channel.
    full=b[y,x].astype(int)
    a=(r[y,x].astype(int)*255+full//2)//full
    v=(g[y,x].astype(int)*255+full//2)//full
    assert np.all((a%16>=5)&(a%16<=11)&(v%8>=1)&(v%8<=7))
    return y,x,(a//16+16*(v.astype(int)//8))


def captures(root,rows):
    if read_json(root.parent/"build.json").get("mode16") in ("prior","current"):
        return [int(s) for s in re.findall(r"H16 exposure=(\d+)",(root/"H16.log").read_text())]
    fields=list(map(int,read_json(root/"run.json")["config"].split()))
    step=fields[-1]
    assert step>0
    return list(range(0 if step>1000 else fields[4],len(rows),step-1000 if step>1000 else step))


def sample(arm,label):
    root=RESULTS/arm/label
    _,_,rows=read(root)
    side=companion(root,rows,True)
    photos=frames(arm,label)
    ticks=captures(root,rows)
    assert len(photos)==len(ticks)
    world=read_json(world_for(arm))
    sites=world["sites"]
    family=read_json(RESULTS/"models.json")["assets"]
    cost=np.asarray([[q["triangles"] for q in a["lod"]] for a in family])
    records=[]
    for f,k in zip(photos,ticks):
        r=rows[k]
        seen=side["history"][k]
        quality={}
        y,x,ids=marker(f,quality)
        if r["screen"]&1:
            assert len(ids)==0
            continue
        hits=np.bincount(ids,minlength=len(sites))
        included=set(map(int,np.flatnonzero(hits)))
        assert included<=seen.keys(),(arm,label,k,included-seen.keys())
        groups={}
        for g in world["groups"]:
            members=range(g["first"],g["first"]+g["count"])
            visible=included.intersection(members)
            submitted=seen.keys()&set(members)
            if not submitted:continue
            center=g["box"][:3];d=np.linalg.norm(np.array(center)-[r["x"],r["eye"],r["z"]])
            total=int(sum(hits[j] for j in visible))
            obj=dict(distance=float(d),emitted=len(submitted),objects=len(visible),pixels=total)
            if total:
                sel=(ids>=members.start)&(ids<members.stop)
                xx=x[sel];yy=y[sel]
                obj["bounds"]=[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())]
            groups[g["name"]]=obj
        byLOD=[sum(seen[j]==i for j in included) for i in (1,2,3)]
        visibleTri=sum(int(cost[sites[j]["kind"],seen[j]-1]) for j in included)
        records.append(dict(k=k,**quality,pixels=len(ids),seen=len(included),visibleByLOD=byLOD,
            submitted=len(seen),submittedByLOD=[r["n0"],r["n1"],r["n2"]],total=r["decor"],
            hiddenTriangles=r["decor"]-visibleTri,groups=groups,
            coverage={str(j):int(hits[j]) for j in sorted(included)}))
    assert records
    report=dict(arm=arm,label=label,stride=ticks[1]-ticks[0],source=hashlib.sha256(photos).hexdigest(),
                frames=records,summary={k:dist([r[k] for r in records]) for k in
                ("seen","submitted","pixels","hiddenTriangles","total","blendedExcluded")})
    save_json(RESULTS/"pixels16"/arm/(label+".json"),report)
    return report


if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,*labels=job.split(":")
        if not labels:labels=[p.parent.name for p in (RESULTS/arm).glob("*/H16.bin.gz")]
        for label in labels:
            info=sample(arm,label);s=info["summary"]
            print(arm,label,len(info["frames"]),*[round(s[k]["mean"],1) for k in ("submitted","seen","hiddenTriangles","total")],
                  info["frames"][-1]["groups"].get("Bell market",{}).get("pixels",0))
