"""Recheck the observed return failures and constrain changes to the site table."""
from foot16 import *
import struct


def data():
    manifest=read_json(RESULTS/"SOURCES.json")
    old=read_json(RESULTS/"catalogues/packed.json")
    new=read_json(RESULTS/"catalogues/anchored.json")
    raw=[(WORK/"assets"/(x["variant"]+".bin")).read_bytes() for x in (old,new)]
    assert len(raw[0])==len(raw[1])==new["sizes"]["bytes"]
    assert [hashlib.sha256(v).hexdigest() for v in raw]==[old["library"],new["library"]]
    groups=new["groups"];sites=new["sites"]
    first=len(raw[0])-64*len(sites)
    head=first-32*len(groups)
    assert head==sum(new["pieces"][k] for k in ("actor","header","meshes","texture"))
    assert raw[0][:head]==raw[1][:head]
    for i,g in enumerate(groups):
        k=head+i*32
        assert raw[0][k+24:k+32]==raw[1][k+24:k+32]
    margin=[];moved=[];unchanged=[]
    for i,(before,after) in enumerate(zip(old["sites"],sites,strict=True)):
        k=first+i*64
        assert raw[0][k+40:k+64]==raw[1][k+40:k+64]
        assert all(before[key]==after[key] for key in ("id","cluster","name","kind","c","s","scale","near","mid","reach"))
        if before["cluster"] in new["shifts"]:moved.append(i)
        else:
            assert all(before[key]==after[key] for key in ("x","z","pivot","base"))
            unchanged.append(i)
        floor=struct.unpack_from("<f",raw[1],k+36)[0]
        margin.extend(float(h-floor) for h in after["minima"])
    assert len(margin)==7*len(sites) and min(margin)>.2198
    units={}
    for arm in manifest["release"]:
        base="pre_"+arm
        if base not in manifest["builds"]:continue
        b,a=(manifest["builds"][k] for k in (base,arm))
        assert b["config"]==a["config"] and b["source"]==a["source"]
        units[arm]=len(a["source"])
    report=dict(identicalUnits=units,placementOffset=head,bytesIdenticalBeforePlacement=head,
         sites=len(sites),translatedSites=moved,stationarySites=unchanged,translatedGroups=new["shifts"],
         spacing=new["gap"],lattices=len(margin),minFloatAllowance=min(margin),
         largestDrop=max(q["base"]-q["foot"] for q in sites),
         earlierRisk=max(q["foot"]-min(q["minima"]) for q in old["sites"]),
         earlierExtension=max(q["foot"]-min(q["minima"])+.22 for q in old["sites"]),
         changeBytes=sum(a!=b for a,b in zip(*raw)))
    save_json(RESULTS/"foundation16.json",report)
    print("Placement only",len(units),head,len(moved),len(unchanged),len(margin),min(margin),flush=True)


def previous():
    old=Path(os.environ["H16_RESEARCH"])/"results"
    current=RESULTS/"catalogues/anchored.json"
    lib,xyz,offsets,lows,highs,mesh,world=setup(current)
    sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
    answers=np.empty(len(xyz),dtype="<f8")
    checked=[]
    for a,l in [("tripC","long20-q1"),("tripC","long40-q1"),("returnC","long40-east")]:
        label=l+"_10_1_3"
        rows=read(old/a/label)[2]
        doc=read_json(old/"foot16"/a/(label+".json"))
        assert len(doc["partial"])==doc["exposed"]
        for k,j,t,g in doc["partial"]:
            r=rows[k]
            q.rebuild(sim,r,None)
            ids=np.array([3*j+t],"<i4")
            lib.support16(sim.output.ctypes.data,len(sim.output),xyz.ctypes.data,offsets.ctypes.data,
                          ids.ctypes.data,1,answers.ctypes.data)
            b,c=offsets[3*j+t:3*j+t+2]
            assert min(answers[b:c])>-1e5
            new=float(xyz[b,1]-min(answers[b:c]))
            assert new<0
            checked.append(dict(route=l,k=k,site=j,lod=t,previousGap=g,revisedGap=new,source=sha(old/a/label/"H6.bin.gz")))
    save_json(RESULTS/"returnChecks16.json",checked)
    print("Former return gaps checked",len(checked),max(q["revisedGap"] for q in checked),flush=True)


if __name__=="__main__":
    data()
    if "previous" in sys.argv:previous()
