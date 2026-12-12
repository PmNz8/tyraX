"""Separate depth, dragon coverage, clipping and small projected geometry."""
from visibility16 import *
import matrix16


def cases():
    for _,a,l in plan(("depth",)):
        if a=="idC" and not l.startswith("far"):
            yield a,l,l.replace("_1_3_","_1_2_")


def run():
    matrix16.use_disc(True)
    for a,l,other in cases():matrix16.launch(a,other)


def view(a,l):
    root=RESULTS/a/l
    m,_,rr=read(root)
    return rr,companion(root,rr,True)["history"],frames(a,l),captures(root,rr)


def field(pixels):
    y,x,idx=marker(pixels)
    out=np.full((448,448),-1,dtype="<i2")
    out[y,x]=idx
    return out


def same_view(r,q):
    # Removing the actor eliminates animation-only fields.
    return (all(r[k]==q[k] for k in ("x","eye","z","h","yaw","pitch","px","pz","tri","moved"))
            and np.array_equal(r["active"],q["active"]) and np.array_equal(r["plan"],q["plan"]))


def evaluate():
    shots=[];checks=[];exclude=Counter();classes=defaultdict(Counter)
    examples=[]
    for a,l,other in cases():
        original,live,raw,ticks=view(a,l)
        alt,ids,mask,steps=view(a,other)
        assert steps==ticks and len(mask)==len(raw)==len(steps)
        route=l.split("-")[0]
        witnesses=defaultdict(list)
        for rec in read_json(RESULTS/"rays16"/(l+".json")):witnesses[rec["k"]].append(rec)
        registered={r["k"]:r for r in read_json(RESULTS/"pixels16"/a/(l+".json"))["frames"]}
        assert all(not r["actors"] for r in alt)
        for i,k in enumerate(steps):
            if k not in registered:continue
            if (not k or alt[k]["screen"]&1 or
                not all(same_view(original[j],alt[j]) and live[j]==ids[j] for j in (k-1,k))):
                exclude[route]+=1
                for rec in witnesses[k]:classes[rec["category"]]["unpaired"]+=1
                continue
            withActor=field(raw[i]);without=field(mask[i])
            buildings=set(live[k])
            def counts(image):
                values=np.bincount(image[image>=0],minlength=236)
                assert set(np.flatnonzero(values))<=buildings
                return values
            x,y=counts(withActor),counts(without)
            before=registered[k]
            assert int((x>0).sum())==before["seen"] and int(x.sum())==before["pixels"]
            covered=int(np.count_nonzero((without>=0)&(withActor<0)))
            unexpected=int(np.count_nonzero((withActor>=0)&(without!=withActor)))
            revealed=[int(j) for j in np.flatnonzero((y>0)&(x==0))]
            shots.append(dict(route=route,k=k,submitted=len(buildings),visible=before["seen"],
                masked=len(buildings)-int((x>0).sum()),revealed=len(revealed),
                maskedWithout=len(buildings)-int((y>0).sum()),
                pixels=before["pixels"],pixelsWithout=int(y.sum()),covered=covered,unexpected=unexpected))
            for rec in witnesses[k]:
                j=rec["site"]
                assert x[j]==0
                state="actor" if y[j]>0 else "zeroWithoutActor"
                classes[rec["category"]][state]+=1
                checks.append(dict(**rec,result=state,withoutActorPixels=int(y[j])))
            if unexpected and len(examples)<10:
                examples.append(dict(route=route,k=k,unexpected=unexpected))
        print(route,len(ticks),exclude[route],flush=True)
    total={k:sum(r[k] for r in shots) for k in shots[0] if k not in ("k","route")}
    assert total["visible"]+total["masked"]==total["submitted"]
    info=read_json(RESULTS/"visibility16.json")["occlusion"]
    assert {k:sum(v.values()) for k,v in classes.items()}==info
    series(RESULTS/"coverFrames16.csv",shots)
    series(RESULTS/"coverRays16.csv",checks)
    save_json(RESULTS/"cover16.json",dict(matched=len(shots),unmatched=exclude,observations=total,
              classes=classes,exceptions=examples))
    print(len(shots),total,dict(classes),flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="run":run()
        elif job=="report":evaluate()
        else:raise KeyError(job)
