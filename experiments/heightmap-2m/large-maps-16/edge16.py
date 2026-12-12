"""Investigate single-update list reversals separately from true LOD switches."""
import csv
from continuity16 import boxes,distances
from visibility16 import *
import matrix16


def find():
    for record in csv.DictReader((RESULTS/"continuity16.csv").open(encoding="utf-8")):
        if not int(record["onOffABA"]):continue
        arm,label=record["arm"],record["label"]
        folder=RESULTS/arm/label
        m,_,rows=read(folder)
        h=companion(folder,rows,True)["history"]
        for k in range(m["prepare"]+1,len(rows)-1):
            if any(r["screen"]&1 for r in rows[k-1:k+2]):continue
            before,now,after=h[k-1:k+2]
            for j in sorted(before.keys()|now.keys()):
                if before.get(j)==after.get(j) and (j in before)!=(j in now):
                    yield arm,label,k,j,now.get(j) or before[j]


def probe_name(label,k):
    assert 0<k<64000
    return label+"_"+str(1000+k)


def run():
    matrix16.use_disc(False)
    for arm,label,k,j,v in find():
        assert arm=="C16" and read_json(RESULTS/arm/label/"run.json")["disc"]==read_json(RESULTS/"SOURCES.json")["baseline"]["sha256"]
        cap=probe_name(label,k)
        for build in ("idC","CX"):matrix16.launch(build,cap)


def check(with_images):
    cases=[]
    for arm,label,k,j,v in find():
        folder=RESULTS/arm/label
        rows=read(folder)[2];live=companion(folder,rows,True)["history"]
        world=read_json(world_for(arm));site=world["sites"][j]
        b,t,groups,extent=boxes(world)
        geom=setup(world_for(arm))[5][3*j+v-1]
        chosen=dict(arm=arm,label=label,k=k,site=j,name=site["name"],cluster=site["cluster"],
                    level=v-1,corners=int(geom.size//3),steps=[])
        for i in range(k-1,k+2):
            r=rows[i]
            cam=np.array([[r[x] for x in ("x","eye","z","yaw","pitch")]])
            cam[:,:3]=cam[:,:3].astype("f")
            d,p=distances(cam,b)
            # Project actual, transformed vertices of the active level in a
            # coordinate system whose origin is the centre of the GS image.
            xy=np.asarray([project(r,x+16384,z+16384,y) for x,y,z in geom.reshape(-1,3)])
            lo,hi=xy.min(0),xy.max(0)
            assert lo[2]>0
            margin=max(lo[0],lo[1],-hi[0],-hi[1])-224.
            chosen["steps"].append(dict(k=i,submittedLevel=live[i].get(j,0)-1,
                boundsDistance=float(d[0,j+len(extent)]),planeClearance=float(p[0,j+len(extent)]),
                minXYZ=lo.tolist(),maxXYZ=hi.tolist(),outsideByPixels=float(margin)))
        if with_images:
            cap=probe_name(label,k)
            shots=sample("idC",cap)
            q=next(rec for rec in shots["frames"] if rec["k"]==k)
            chosen["idPixels"]=q["coverage"].get(str(j),0)
            chosen["photos"]=[]
            for tag in ("idC","CX"):
                root=RESULTS/tag/cap
                rr=read(root)[2];other=companion(root,rr,True)["history"]
                assert all(same(rows[i],rr[i]) and live[i]==other[i] for i in range(k-1,k+2))
                shot=photo(tag,cap,captures(root,rr).index(k),f"przejscia/list-{k}-{tag}.png")
                chosen["photos"].append(shot)
        print(arm,label,k,j,chosen["steps"][1],chosen.get("idPixels"),flush=True)
        cases.append(chosen)
    assert len(cases)==read_json(RESULTS/"continuity16.json")["sums"]["onOffABA"]
    save_json(RESULTS/("edge16.json" if with_images else "project16.json"),cases)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="run":run()
        elif job in ("check","project"):check(job=="check")
        else:raise KeyError(job)
