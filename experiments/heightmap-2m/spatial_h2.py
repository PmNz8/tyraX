"""Common world-space delivery screen for the diagnostic route prefixes."""
import csv,gzip,io,zipfile
from analyze import *


def episodes(w,route,case):
    a=setup(w)
    import depth
    results=w/"q/experiments/terrain-dvd-stage7/results"
    meta=zipfile.ZipFile(results/"metadata.zip")
    q=json.loads((results/"summary.json").read_text())["primary"]
    h,rows,_,cams,b=decode(w/"runs/H2"/case)
    off=h["offset"]
    n,lost=struct.unpack_from("<2I",b,off)
    assert not lost
    trace=np.frombuffer(b,dtype="<u4",count=6*n,offset=off+8).reshape(-1,6)
    last={};ages=[];reused=[];rebuilt=[]
    for f,word,ready,gen,u,v in trace.tolist():
        node=word>>8
        assert ready and ready<=f+1 and gen
        if node not in last or last[node][1]!=ready:
            ages.append(f+1-ready)
        if node in last and f-last[node][0]>1:
            (reused if last[node][1]==ready else rebuilt).append(f-last[node][0])
        last[node]=(f,ready)
    def distribution(seq):
        return dict(count=len(seq),indices=np.percentile(seq,[0,50,95,100]).tolist() if seq else [])
    residency=dict(readyToDraw=distribution(ages),returns=distribution(reused),newGeneration=distribution(rebuilt))
    arms={"H2":rows}
    draws={}
    count=len(rows)
    for arm,group in [("B","control"),("R123L","renderer")]:
        label=f"{arm}-{route}-light-1-1"
        key=q[label]["camera"][:16]
        base=f"primary/runs/{label}/{route}/guest"
        path=w/"compare"/arm/route
        (path/"guest").mkdir(parents=True,exist_ok=True)
        for z,name in [(meta,"run.json"),(zipfile.ZipFile(results/f"raw-{group}.zip"),"payload.bin")]:
            (path/"guest"/name).write_bytes(z.read(base+"/"+name))
        header,r,m,events,raw=a.unpack(path)
        ref=np.array([[v[k] for k in a.CAM] for v in r[:count]],dtype="<u4").view("<f4")
        assert np.array_equal(cams[:,:3],ref[:,:3]) and np.max(abs(cams-ref))<=1e-6
        arms[arm]=r
        draws[arm]=a.surfaces(header,r,events)[1]
    wanted=list(csv.reader(io.StringIO(gzip.decompress(meta.read("primary/targets-"+key+".csv.gz")).decode())))[1:count+1]
    from pack_regular import rectangles
    rect=rectangles(16)
    # Cells of 8 m are the smallest independently masked PR5 quadrant.
    # Require the full frozen target rectangle, including its off-camera part.
    active={};done=[]
    def regions(f):
        for arm,frames in draws.items():
            step=np.full((128,128),255,dtype="B")
            for node,mask in frames[f].items():
                x,z,width,_=rect[node];i,j,n=x//4,z//4,width//4
                step[j:j+n,i:i+n]=width//16
            yield arm,step,step
        raw=np.full((128,128),255,dtype="B");native=raw.copy()
        for _,id_,prepared,gen,u,v in trace[np.searchsorted(trace[:,0],f):np.searchsorted(trace[:,0],f+1)].tolist():
            l,x,z,mask=id_>>24,(id_>>16)&255,(id_>>8)&255,id_&255
            d=1<<l
            for k in range(4):
                if mask&(1<<k):continue
                i,j=(2*x+k%2)*d,(2*z+k//2)*d
                raw[j:j+d,i:i+d]=d
                if u==v==0x04000400:native[j:j+d,i:i+d]=d
        yield "H2",raw,native
    for f,(index,text) in enumerate(wanted):
        assert int(index)==f
        keys={tuple(map(int,k.split(":"))) for k in text.split()}
        for k in set(active)-keys:
            done.append(dict(active.pop(k),end=f))
        maps=list(regions(f))
        for k in keys:
            node,mask=k
            x,z,width,_=rect[node];i,j,n=x//4,z//4,width//4
            ep=active.setdefault(k,dict(node=node,mask=mask,birth=f,x=2*x-512,z=2*z-512,width=2*width,step=width//8))
            for arm,raw,native in maps:
                if arm in ep:continue
                s=np.s_[j:j+n,i:i+n]
                worst=int(raw[s].max())
                if worst==255:continue
                ep.setdefault(arm+"Cover",f)
                if arm!="H2" and node in draws[arm][f] and draws[arm][f][node]&~mask:continue
                if worst<=width//16:
                    ep.setdefault(arm+"Grid",f)
                    if int(native[s].max())<=width//16:
                        ep[arm]=f
    done.extend(dict(e,end=count) for e in active.values())
    held=[e for e in done if e["end"]-e["birth"]>=30]
    result={}
    for arm,r in arms.items():
        stats=dict(total=len(held),onTime=0,late=0,expired=0,open=0,gridOnTime=0,coverOnTime=0)
        for e in held:
            for suffix in ("Cover","Grid",""):
                name=arm+suffix
                if name in e:
                    f=e[name];ticks=r[f]["set"]+r[f]["ended"]-r[e["birth"]]["set"]
                    e[name+"Ms"]=ticks/294912
                    if ticks<=30*4920115:stats[suffix.lower()+"OnTime" if suffix else "onTime"]+=1
                    elif not suffix:stats["late"]+=1
                elif not suffix:stats["open" if e["end"]==count else "expired"]+=1
        result[arm]=stats
    write(w/"runs/H2"/case/"episodes.json",json.dumps(dict(summary=result,residency=residency,episodes=done),indent=2))
    print(case,result)
if __name__=="__main__":
    w=Path(sys.argv[1]).resolve()
    for route,case in [("T1","trace-turn"),("circuit","trace-low"),("T320","trace-flight"),("circuit","trace-lap")]:episodes(w,route,case)
