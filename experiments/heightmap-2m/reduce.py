"""Reduce verified transfers. Durations are guest milliseconds, memory in bytes."""
from analyze import *
from run import MAIN
import zipfile,re,subprocess,os
MS=294912
def quant(values):
    v=np.asarray(values,dtype=float)
    return dict(zip(["mean","p50","p95","p99","max"],map(float,[np.mean(v),*np.percentile(v,[50,95,99,100])])))
def summary(r):
    times={k:quant([i[k]/MS for i in r]) for k in "work period late select prepare service submit decode poll terrain operation end stall visit recycle".split() if k in r[0]}
    counters={k:dict(sum=sum(i[k] for i in r),max=max(i[k] for i in r),frames=sum(i[k]>0 for i in r)) for k in
              "triangles packages records hash transaction job funding page live retired generation warm warmCount top journal reasons scan progress tags io crc sent ready physical first maxAge returns maxReturn cancel full flags".split()+[f"tri{i}" for i in range(7)] if k in r[0]}
    return dict(n=len(r),times=times,counts=counters,above10=sum(i["work"]>10*MS for i in r),aboveField=sum(i["work"]>4920115 for i in r),
                above15k=sum(i["triangles"]>15000 for i in r),periodLate=sum(i["period"]>4920115+.1*MS for i in r),
                noPack=sum(i["funding"]==0 for i in r),noNative=sum(i["transaction"]==0 for i in r))
def static(w):
    os.environ["PATH"]=os.environ["TYRAX_EE_RUNTIME"]+os.pathsep+os.environ["PATH"]
    nm=Path(os.environ["PS2DEV"])/"ee/bin/mips64r5900el-ps2-elf-nm.exe"
    txt=subprocess.check_output([nm,"-S","-C",w/"H2-final/H2.elf.sym"],text=True)
    symbols={s:int(n,16) for n,s in re.findall(r"^\w+ (\w+) [BbDdVRr] ((?:heightflight::|h2::|h2trace::|T2m::HM_0_HEIGHTS).*)$",txt,re.M)}
    assert symbols["T2m::HM_0_HEIGHTS"]==1052676
    return symbols
def reduce(w,partial=False):
    a=setup(w)
    q=json.loads((w/"q/experiments/terrain-dvd-stage7/results/summary.json").read_text())
    out=dict(symbols=static(w),reference=q["pooled"],cases={},windows={},ram={},controls={})
    for arm in ["B","R123L"]:
        path=w/"qrun/runs"/f"{arm}-quick-light-1-1"/"quick"
        h,r,_,_,_=a.unpack(path)
        assert json.loads((path/"guest/run.json").read_text())["embedded_elf"]["sha256"]==q["primary"][arm+"-T1-light-1-1"]["identity"]["elf"]
        out["controls"][arm]=quant([x["work"]/MS for x in r[1:]])
    pooled=[];pairs={}
    for path in sorted((w/"runs").glob("*/*")):
        label,name=path.parent.name,path.name
        if label not in ("H2","probe","R1","pressure","small","object","H2near") or not (path/"guest/payload.bin").exists():continue
        h,r,m,c,b=decode(path)
        digest=hashlib.sha256(c.tobytes()).hexdigest()
        key=name if label=="H2" else label+"/"+name
        d=out["cases"][key]=summary(r[1:])
        d.update(header=h,camera=digest,first=r[0],last=r[-1],loadMs=h["posBase"]/MS,boundsMs=h["colorBase"]/MS,initMs=h["store"]/MS,
                 firstEndMs=(r[0]["set"]+r[0]["ended"])/MS,firstComplete=next((i for i,x in enumerate(r) if not x["flags"]),None))
        d["speed"]=float(np.linalg.norm(np.diff(c[:,[0,2]],axis=0),axis=1).sum()*MS*1000/(r[-1]["set"]-r[0]["set"]))
        if name in ("flight","m0-flight"):out["windows"][key+"Moving"]=summary(r[121:])
        if name=="turn":out["windows"][key+"At"]=summary(r[1188:1189])
        if name in ("turn","low","flight") and label=="H2":
            _,alt,_,altcams,_=decode(w/"runs/H2"/("m0-"+name))
            assert np.array_equal(c,altcams)
            d["changedCounts"]=sum(any(x[k]!=y[k] for k in ["triangles","packages","records"]+[f"tri{i}" for i in range(7)]) for x,y in zip(r,alt))
        if label=="probe":
            sys.path.insert(0,str(w/"q/experiments/terrain-dvd-stage7"))
            import attribution as t
            details,ledger=t.read(h,r,b)
            d["probeSelfMs"]={k:sum(v[k] for v in details[1:])/MS for k in t.SCOPES}
            d["probeCounts"]={k:sum(v[k] for v in details[1:]) for k in "bakedBuilds bakedHits retainedBuilds retainedHits stampHits packets launches vifQwords copiedBytes scratchBytes".split()}
            d["changes"]=len(ledger)
        if label!="H2":continue
        if name in MAIN:
            assert all(i["cut"]==sum((i[f"tri{l}"]//2)<<(2*l) for l in range(7))<=262144 for i in r)
            d["emptyViews"]=sum(i["triangles"]==0 for i in r)
            d["firstDetailEndMs"]=(r[d["firstComplete"]]["set"]+r[d["firstComplete"]]["ended"])/MS
            route,num=name.split("-")
            for arm,group in [("B","control"),("R123L","renderer")]:
                ref=f"{arm}-{route}-light-1-{num}"
                expected=q["primary"][ref]["camera"]
                if digest==expected:continue
                assert route=="circuit"
                with zipfile.ZipFile(w/f"q/experiments/terrain-dvd-stage7/results/raw-{group}.zip") as z:
                    raw=z.read(f"primary/runs/{ref}/{route}/guest/payload.bin")
                header,=a.records(raw,0,1,a.HEAD)
                rows=a.records(raw,len(a.HEAD)*4,header["count"],a.ROW,4,header["stride"])
                target=np.array([[row[k] for k in a.CAM] for row in rows],dtype="<u4").view("<f4")
                assert hashlib.sha256(target.tobytes()).hexdigest()==expected
                assert np.array_equal(c[:,:3],target[:,:3]) and np.max(abs(c-target))<=1e-6
                d["delta"+arm]=np.max(abs(c-target),axis=0).tolist()
            pooled.extend(r[1:])
            if route in ("T320","T340"):
                d["straightSpeed"]=float(np.abs(np.diff(c[120:1321,0])).sum()*MS*1000/(r[1320]["set"]-r[120]["set"]))
            if name=="T2-1":
                for tag,lo,hi in [("steady",1800,1920),("restart",1920,2400)]:out["windows"][tag]=summary(r[lo:hi])
                assert (c[1320:1920]==c[1320]).all()
            if name=="T1-1":out["windows"]["turn"]=summary(r[1184:1196])
            if name=="circuit-1":
                for tag,lo,hi in [("warm",90,120),("rotate",660,840),("subcell",840,1020),("edge",1200,2940),("return",2940,3000)]:
                    out["windows"][tag]=summary(r[lo:hi])
                d["crossings"]=int(np.any(np.diff(np.floor((c[:,[0,2]]+512)/16),axis=0)!=0,axis=1).sum())
                d["laps"]=[m[i] for i in range(len(m)) if m[i]["frame"]%3660==3659]
            if route in ("T1","T2","circuit"):pairs[name]=(h,r,m)
        elif name.startswith("zero-"):pairs[name]=(h,r,m)
    stat=sum(out["symbols"].values())
    for name,(h,r,m) in pairs.items():
        z="zero-"+name.split("-")[0]
        if name.startswith("zero") or z not in pairs:continue
        zh,zr,zm=pairs[z]
        assert out["cases"][name]["camera"]==out["cases"][z]["camera"] and h["size"]==zh["size"]
        assert [x["frame"] for x in m]==[x["frame"] for x in zm]
        stack=max(x["stack"] for x in m)
        out["ram"][name]=dict(static=stat,stack=stack,observer=h["size"],
            live=stat+max(x["heap"]-y["heap"]+x["stack"] for x,y in zip(m,zm)),
            reserved=stat+max(x["heap"]+x["free"]-y["heap"]-y["free"]+x["stack"] for x,y in zip(m,zm)),
            watermark=stat+max(x["heapHigh"]-y["heapHigh"] for x,y in zip(r,zr))+stack,
            envelope=stat+h["maxHeap"]-min(x["heap"] for x in zm)+stack,
            observed={k:max(x[k] for x in m) for k in m[0]},
            paired=quant([(x["work"]-y["work"])/MS for x,y in zip(r[1:],zr[1:])]))
    if pooled:out["pooled"]=summary(pooled)
    if not partial:assert len(pooled)==64488 and len(out["ram"])==8
    write(w/"summary.json",json.dumps(out,indent=2))
    print(len(pooled),list(out["cases"]),list(out["ram"]))
if __name__=="__main__":reduce(Path(sys.argv[1]).resolve(),"--partial" in sys.argv)
