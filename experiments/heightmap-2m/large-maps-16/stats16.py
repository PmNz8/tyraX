"""Independently replay changes, reconcile counters and keep unclipped timing distributions."""
import struct
from lab16 import *

SCHEMA=2

SHORTS=[*[k+str(i) for k in ("v","n","tri") for i in range(3)],
        "toMid","toFar","toNear","fromFar","changes","groups","tests","reduced","dropped"]
COSTS="service choose io publish bake pack contact begin uv send drain finish align modelSend actorTicks objectTicks modelRelease".split()
VILLAGE="test16 expand16 submit16 object16".split()
LEVELS=SHORTS[:9]+["groups","tests"]
RESOURCES=("submitted decor reused rebuilt candidates tri objectBags terrainBags issued resident bytesGS heap "
           "farthest seq packets qwords inflight pressure").split()


def companion(folder,rows,collect=False):
    path=folder/"H16.bin.gz"
    if not path.exists():return None
    raw=gzip.decompress(path.read_bytes())
    magic,n,changes,stride,groups,count,capacity,trial=struct.unpack_from("<8I",raw)
    assert magic==0x53423136 and n==len(rows) and stride in (44,48)
    assert len(raw)==32+n*stride+changes*4
    events=np.frombuffer(raw,"<u4",changes,32+n*stride)
    assert np.all(events[1:]>=events[:-1])
    world=read_json(world_for(folder.parent.name))
    assets=read_json(RESULTS/"models.json")["assets"]
    assert count==len(world["sites"]) and groups==len(world["groups"])
    costs=np.array([[0]+[l["triangles"] for l in assets[s["kind"]]["lod"]] for s in world["sites"]])
    state=[0]*count
    seen={}
    history=[]
    i=0
    switches=[]
    for k,r in enumerate(rows):
        assert r["k"]==k
        select,send,*small=struct.unpack_from("<2I18H",raw,32+stride*k)
        r["copies"],r["copied"]=struct.unpack_from("<HH",raw,76+stride*k) if stride==48 else (0,0)
        r.update(zip(SHORTS,small))
        r["test16"]=select
        r["submit16"]=send
        r["expand16"]=r["objectTicks"]-select
        r["object16"]=r["objectTicks"]+send
        assert r["expand16"]>=0 and r["modelSend"]>=send
        step=[0]*4
        for _ in range(r["changes"]):
            e=int(events[i]);i+=1
            j=(e>>2)&16383;v=e&3
            old=state[j]
            assert e>>16==k and v!=old
            state[j]=v
            if old and v:
                switches.append([k,j,old-1,v-1])
                step[old-1 if old<v else old]+=1
            if v:seen[j]=v
            else:del seen[j]
        if collect:history.append(dict(seen))
        assert step==small[9:13]
        assert sum(small[:3])==r["candidates"]
        assert sum(small[3:6])==r["submitted"]==len(seen)
        assert r["reused"]+r["rebuilt"]==len(seen)
        assert sum(small[6:9])==r["decor"]<=capacity
        if k==0 or r["changes"]:
            tally=[0]*6
            for site,lod in seen.items():
                tally[lod-1]+=1;tally[lod+2]+=int(costs[site,lod])
        assert tally==small[3:9],(tally,small[:9])
    assert i==changes
    return dict(cap=capacity,trial=trial,switches=switches,history=history)


def dist(v):
    x=np.asarray(v,dtype=np.float64)
    return dict(mean=float(x.mean()),p95=float(np.percentile(x,95)),p99=float(np.percentile(x,99)),
                peak=float(x.max()))


def distribution(rows,keys):
    if not rows:return dict(n=0)
    out={"n":len(rows)}
    a=np.asarray([[r[k] for k in keys] for r in rows],dtype=np.float64)
    for i,k in enumerate(keys):
        if k in COSTS or k in VILLAGE:a[:,i]/=MS
    values=np.vstack((a.mean(axis=0),np.percentile(a,[95,99],axis=0),a.max(axis=0)))
    for k,v in zip(keys,values.T):
        out[k]=dict(zip(("mean","p95","p99","peak"),v.tolist()))
    out.update(over10=sum(r["service"]>MS*10 for r in rows),
               late=sum(r["service"]>MS*GAME for r in rows),
               lost=sum(max(0,round(r["interval"]/MS/GAME)-1) for r in rows if r["k"]),
               reads=sum(r["start"]!=NONE for r in rows),
               completed=sum(r["done"]!=NONE for r in rows),
               readBytes=sum(r["bytes"] for r in rows if r["start"]!=NONE),
               evicts=sum(r["evicted"]!=NONE for r in rows),
               reason=sum(bool(r["reason"]) for r in rows),
               blocked=sum(bool(r["asked"]) and not r["moved"] for r in rows),
               blockedStream=sum(bool(r["blocked"]) for r in rows),
               metres=sum(r["moved"] for r in rows),
               peakFrame=max(rows,key=lambda r:r["service"])["k"])
    return out


def evaluate(arm,label):
    p=RESULTS/arm/label
    meta,tail,rows=read(p)
    side=companion(p,rows)
    kept=rows[meta["prepare"]:]
    visible=[r for r in kept if not r["screen"]&1]
    groups={"all":rows,"series":kept,"visible":visible,
            "loading":[r for r in rows if r["screen"]&1],
            "moving":[r for r in visible if r["moved"]]}
    report=dict(schema=SCHEMA,arm=arm,label=label,trace=sha(p/"H6.bin.gz"),config=read_json(p/"run.json")["config"])
    keys=COSTS+RESOURCES
    if side:
        info=(p/"H16.log").read_text()
        init=int(re.search(r"H16 init=(\d+)",info)[1])/MS
        keys=keys+LEVELS+VILLAGE+["copies","copied"]
        transitions={x[0] for x in side["switches"]}
        groups["cross"]=[r for r in visible if r["k"] in transitions]
        groups["noBuildings"]=[r for r in visible if r["submitted"]==0]
        groups["buildings"]=[r for r in visible if r["submitted"]>0]
        groups["change"]=[r for r in visible if r["changes"]]
        groups["steady"]=[r for r in visible if not r["changes"]]
        report.update(init=init,cap=side["cap"],trial=side["trial"],sidecar=sha(p/"H16.bin.gz"),
            switches=len(side["switches"]),directions=[sum(r[k] for r in rows) for k in SHORTS[9:13]],
            changes=sum(r["changes"] for r in rows),reduced=sum(r["reduced"] for r in rows),
            dropped=sum(r["dropped"] for r in rows))
    report["pop"]={g:distribution(samples,keys) for g,samples in groups.items()}
    report["events"]=[{k:r[k] for k in ("k","screen","service","interval","px","pz","tri",
              "decor","submitted","objectTicks","modelSend","drain","finish","align","busy","done","pressure")}
              for r in rows if r["service"]>MS*GAME or (r["k"] and r["interval"]>MS*GAME*1.5)]
    if side:
        report["maxima"]={key:max(rows,key=lambda r:r[key])["k"] for key in VILLAGE+["decor","submitted","service"]}
    return report


def reduce(arm,label,replace=False):
    target=RESULTS/"stats16"/arm/(label+".json")
    if target.exists() and not replace:
        cached=read_json(target)
        if cached.get("schema")==SCHEMA:return cached
    rec=evaluate(arm,label)
    save_json(target,rec)
    return rec


def show(rec):
    a=rec["pop"]["visible"]
    if not a["n"]:return
    print(rec["label"],*[round(a["service"][k],3) for k in ("mean","p95","peak")],
          "maxTri",int(a["decor"]["peak"]),"obj",*[round(a.get("object16",{}).get(k,0),3) for k in ("mean","peak")],
          "LOD",rec.get("switches",0),"guard",rec.get("reduced",0),rec.get("dropped",0),flush=True)


if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,*labels=job.split(":")
        if not labels:labels=[p.parent.name for p in (RESULTS/arm).glob("*/H6.bin.gz")]
        for label in labels:show(reduce(arm,label))
