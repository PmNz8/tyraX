"""Control native visibility with B15, buildings disabled and an extended-range trial."""
from visibility16 import *
import matrix16


def references():
    # Keep route, renderers, disc, height and pose fixed for all sides.
    for _,a,l in plan(("depth",)):
        if a!="idC" or not l.startswith("far"):continue
        d=int(l.split("-")[0][3:])
        arms={"C16":("CX",l),"ID":("idC",l),"B15":("compareB",l),
              "off":("CX",l.replace("_1_3_","_1_1_"))}
        if d>=950:arms["2100"]=("anchoredTrial",l.replace("_10_","_910_"))
        yield d,arms


def forced():
    for suffix in ("market","far80","far250","far600"):
        yield suffix,{f"LOD{i}":("anchoredTrial",f"{suffix}-levels_{i+1}10_1_3_1064") for i in range(3)}


def run():
    matrix16.use_disc(True)
    for _,table in list(references())+list(forced()):
        for variant,(arm,label) in table.items():
            if variant not in ("C16","ID"):launch(arm,label)


def aligned(table):
    data={};ref=None;views={}
    for variant,(a,l) in table.items():
        p=RESULTS/a/l
        meta,_,rr=read(p)
        if a!="compareB":companion(p,rr)
        ts=captures(p,rr)
        i=len(ts)-1
        k=ts[i]
        assert k>150 and not rr[k]["screen"]&1 and k>=meta["prepare"]
        pic=frames(a,l)
        assert len(pic)==len(ts)
        if ref:
            assert k==ref[0] and all(same(rr[j],ref[1][j]) for j in (k-1,k)),(a,l,k)
        else:ref=k,rr
        views[variant]=pic[i]
        r=rr[k]
        data[variant]=dict(arm=a,label=l,k=k,frame=i,submitted=r["submitted"],tri=r["decor"],
            perLOD=[r[f"n{j}"] for j in range(3)] if a!="compareB" else None,
            x=r["x"],y=r["eye"],z=r["z"],height=r["h"])
    return data,views


def delta(one,two):
    return np.max(np.abs(one[:,:,:3].astype(int)-two[:,:,:3].astype(int)),axis=2)


def report():
    world=read_json(RESULTS/"catalogues/anchored.json")
    g=next(g for g in world["groups"] if g["name"]=="Bell market")
    measurements=[];extra=[];comparison=[]
    for d,table in references():
        data,views=aligned(table)
        c=data["C16"]
        metres=float(np.linalg.norm(np.array(g["box"][:3])-[c["x"],c["y"],c["z"]]))
        y,x,idx=marker(views["ID"])
        market=(idx>=g["first"])&(idx<g["first"]+g["count"])
        index=data["ID"]
        known=read_json(RESULTS/"pixels16"/index["arm"]/(index["label"]+".json"))["frames"][-1]
        assert known["k"]==c["k"] and np.count_nonzero(market)==known["groups"].get(g["name"],{}).get("pixels",0)
        assert data["off"]["submitted"]==data["off"]["tri"]==0
        change=delta(views["C16"],views["off"])
        on=change[y[market],x[market]]
        other=delta(views["B15"],views["off"])
        excess=delta(views["C16"],views["2100"]) if "2100" in views else None
        # The market mask is the post-depth evidence. Count perceptual proxies only
        # inside this mask. Keep whole-screen comparisons separately.
        measurements.append(dict(route=d,metres=metres,k=c["k"],height=c["height"],buildings=c["submitted"],
             marketVisible=len(np.unique(idx[market])),marketPixels=len(on),marketAbove0=int(np.count_nonzero(on)),
             marketAtLeast16=int((on>=16).sum()),marketAtLeast32=int((on>=32).sum()),
             marketAtLeast64=int((on>=64).sum()),allAtLeast32=int((change>=32).sum()),
             b15AtLeast32=int((other>=32).sum()),b15Buildings=data["B15"]["submitted"],
             extendedExtraBuildings=data["2100"]["submitted"]-c["submitted"] if excess is not None else None,
             extendedExtraTri=data["2100"]["tri"]-c["tri"] if excess is not None else None,
             extendedChanged32=int((excess>=32).sum()) if excess is not None else None))
        for key,z in data.items():
            z["photo"]=photo(z["arm"],z["label"],z["frame"],f"odleglosc/{round(metres):04d}m-{key}.png")
        extra.append(dict(route=d,metres=metres,frames=data))
    for label,table in forced():
        data,views=aligned(table)
        for i,(key,z) in enumerate(data.items()):
            assert z["submitted"]==z["perLOD"][i]>0 and z["submitted"]==data["LOD0"]["submitted"]
            z["photo"]=photo(z["arm"],z["label"],z["frame"],f"poziomy/{label}-{key}.png")
            z["strongVsLOD0"]=int((delta(views[key],views["LOD0"])>=32).sum())
        comparison.append(dict(route=label,frames=data))
    series(RESULTS/"readable16.csv",sorted(measurements,key=lambda v:v["metres"]))
    save_json(RESULTS/"readable16.json",dict(ranges=extra,forced=comparison))
    print("Fixed distance and forced tier sets",len(extra),len(comparison),flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        {"run":run,"report":report}[job]()
