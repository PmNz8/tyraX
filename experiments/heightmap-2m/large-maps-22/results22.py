"""Paired optical measurements using the stage 21 populations and CP0 definitions."""
from collections import defaultdict
from pathlib import Path
import argparse
import struct
import sys
import numpy as np
from routes22 import CACHE


def r(x):
    return round(float(x),5)


def stats(sample,arm,metric,x):
    return dict(sample=sample,arm=arm,metric=metric,n=len(x),mean_ms=r(x.mean()),
                p95_ms=r(np.percentile(x,95)),p99_ms=r(np.percentile(x,99)),peak_ms=r(x.max()))


def read_trace(folder):
    cfg=list(map(int,(folder/"H6.cfg").read_text().split()))
    a=co.read(folder)
    path=folder/"H6.bin"
    v=(a.panel==0)&(a.step>=cfg[4])
    if cfg[0]==29:
        d=co.detail(path,len(a))
        v&=(a.command>=0)&(a.command<cfg[3]-110)
        assert np.array_equal(a.command[v],np.arange(cfg[3]-110))
    else:
        # The four unchanged historical runs have a cut and a list of
        # requested page keys after each scalar row. Skip those payloads.
        assert cfg[0] in (12,156,161)
        buf=path.read_bytes()
        pos=180
        d=np.empty(len(a),co.DETAIL).view(np.recarray)
        for k in range(len(a)):
            d[k]=np.frombuffer(buf,dtype=co.DETAIL,count=1,offset=pos)[0]
            cnt,active=map(int,d.ticks[k,28:30])
            pos+=co.DETAIL.itemsize
            if cfg[0]>=30:
                flags,=struct.unpack_from("<I",buf,pos)
                pos+=4+4*(active*bool(flags&1)+cnt*bool(flags&2))
            else:
                pos+=8*(cnt+active)
            pos+=4*int(d.io[k,0])
        assert pos==len(buf) and np.array_equal(d.ticks[:,0],a.step)
    assert (d.io[:,3]==a.started).all() and (d.io[:,4]==a.done).all()
    assert (d.ticks[:,31]==a.terrainTris).all()
    return a,d,v


def access(a,d,mask):
    """From the real submit to the first successful poll, including frame granularity."""
    seen=set()
    requests=0
    repeats=0
    latency=[]
    steps=[]
    installs=[]
    pending=None
    for i,(p,e) in enumerate(zip(a,d.io)):
        if e[15]:
            key,start,stamp=pending
            if p.done!=co.NONE:
                assert p.done==key
                if mask[i]:
                    repeats+=int(key in seen)
                    latency.append(((int(e[15])-stamp)&0xffffffff)/co.MS)
                    steps.append(i-start)
                    installs.append(((int(e[16])-int(e[15]))&0xffffffff)/co.MS)
                seen.add(key)
            pending=None
        if p.started!=co.NONE:
            assert pending is None
            if mask[i]:
                requests+=int(p.started in seen)
            pending=int(p.started),i,int(e[17])
    return np.array(latency),np.array(steps),np.array(installs),requests,repeats


def stream(key,arm,a,d,v):
    q,t=a[v],d.ticks[v]
    lag,steps,inst,requests,repeats=access(a,d,v)
    gap=(t[:,28].astype("i4")-t[:,29]).clip(0)
    return dict(route=key,arm=arm,steps=len(q),reads=int((q.started!=co.NONE).sum()),
                sectors=int(q.bytes.sum())//2048,bytes=int(q.bytes.sum()),
                installed=len(inst),evictions=int((q.evicted!=co.NONE).sum()),rereads=requests,
                reinstalled=repeats,cache_max=int(q.pages.max()),queue_steps=int((q.queue!=0).sum()),
                demand_gap=int(gap.sum()),short_plan=int((gap>0).sum()),
                blocked=int(q.blocked.sum()),invalid=int(q.invalid.sum()),
                held=int(np.count_nonzero(q.reason)),missing_fauna=int(q.missing.sum()),
                poll_ms=r(lag.mean()) if len(lag) else "",poll_steps=r(steps.mean()) if len(steps) else "",
                install_ms=r(inst.mean()) if len(inst) else "",service_ms=r(q.service.mean()/co.MS),
                p99_ms=r(np.percentile(q.service/co.MS,99)),late=int((q.service>co.MS*co.G).sum()),
                lost=co.metrics(key,arm,q)["lost"])


def probes(area,out):
    streamed=[]
    profile=[]
    sweep={}
    for arm in ("D51","D63"):
        for key in CACHE:
            a,d,v=read_trace(area/"runs"/arm/key)
            streamed.append(stream(key,arm,a,d,v))
    co.csvfile(out/"cache.csv",streamed)
    for arm in ("M21","M51"):
        for key in ("straight","village176"):
            a,d,v=read_trace(area/"runs"/arm/key)
            # Include startup for install costs. Exclude it from CPU frame averages.
            lag,steps,inst,_,_=access(a,d,np.ones(len(a),bool))
            for metric,values in (("poll",lag),("install",inst)):
                profile.append(dict(**stats(key,arm,metric,values),fresh="",m1="",edges="",grids="",triangles=""))
            tests=[(key,v)]
            if key=="village176":
                tests.append(("pan176",v&(abs(a.pan)>15)))
                sweep[arm]=d.ticks[v,48]
                if arm=="M21":
                    grid_counts=d.ticks[v,50]
                else:
                    assert np.array_equal(grid_counts,d.ticks[v,50])
            for name,mask in tests:
                t=d.ticks[mask]
                for label,col in (("fresh",47),("M1",48),("bake",37),("pack",11)):
                    profile.append(dict(**stats(name,arm,label,t[:,col]/co.MS),
                                        fresh=r(t[:,49].mean()),m1=r(t[:,50].mean()),edges=r(t[:,51].mean()),
                                        grids=r(t[:,29].mean()),triangles=r(t[:,31].mean())))
    co.csvfile(out/"probes.csv",profile)
    co.csvfile(out/"m1-turn.csv",[dict(step=i,grids=int(n),cirrus_ticks=int(sweep["M21"][i]),
                merlin_ticks=int(sweep["M51"][i])) for i,n in enumerate(grid_counts)])


def campaign(area,old,out):
    groups=defaultdict(list)
    totals=defaultdict(list)
    timings=[]
    counters=[]
    incidents=[]
    stream_rows=[]
    retests=[]
    scenes=[]
    play=[]
    for arm in ("Cirrus","D51"):
        cases=[(key,part) for key,route,opts,part in rt.cases(ca.MOVES,False)]
        cases.extend((key,int(cfg.split()[7])) for key,cfg in rt.HISTORY.items())
        for key,part in cases:
            name=key.removesuffix("-ground")
            layer="full" if part else "terrain"
            folder=area/"runs"/arm/key
            baseline=old/"runs"/("Predict" if name=="village176" else "Cirrus")/key
            # Reuse unaffected observations. Retain the identity of every
            # post-survey retest and its first result in a separate table.
            fixed=area/"runs/Fix"/key
            if arm=="D51" and (fixed/"H6.done").exists():
                for label,probe in (("initial",folder),("survey",fixed)):
                    a0,d0,v0=read_trace(probe)
                    retests.append(dict(layer=layer,**stream(name,label,a0,d0,v0)))
                folder=fixed
            if arm=="Cirrus":
                folder=baseline
            for file in ("H6.cfg","T19.cfg"):
                if (baseline/file).exists():
                    assert (folder/file).read_text().split()==(baseline/file).read_text().split()
            a,d,v=read_trace(folder)
            assert not (a.invalid|a.blocked|a.overflow|a.limit).any()
            assert a.h.max()<=256
            q=a[v]
            assert not q.reason.any() or (name=="speed40-q1" and q.reason[0]==16 and not q.reason[1:].any())
            def include(tag,mask):
                groups[arm,layer,tag].append((a[mask],d[mask]))
            include(name,v)
            include("all",v)
            include("entry",(a.panel!=0)|(a.step<int((folder/"H6.cfg").read_text().split()[4])))
            site=next((x for x in rt.VIEWS if name.startswith(x)),None)
            if site:
                include("h"+name[len(site):],v)
                include("pan",v&(abs(a.pan)>15))
            if name=="pilot":
                include("dive",v&(a.command>=1720)&(a.command<2392))
                include("ceiling",v&(a.h>=255.99))
            matched=v.copy()
            if name in ("wallwood-q1","spokes-q1"):
                include("turns",v)
                # Same number of commands after reveal. The shorter optical
                # startup otherwise adds a few stationary tail observations.
                matched[np.flatnonzero(v)[{"wallwood-q1":785,"spokes-q1":799}[name]:]]=False
                include("turns-paired",matched)
            if part:
                include("paired",matched)
            for x in q[(q.service>co.G*co.MS)|((q.interval>=1.5*co.MS*co.G)&(q.step>0))]:
                incidents.append(dict(arm=arm,layer=layer,route=name,step=int(x.step),h=r(x.h),
                                      service_ms=r(x.service/co.MS),interval_ms=r(x.interval/co.MS),
                                      align_ms=r(x.align/co.MS),issued=int(x.started!=co.NONE),
                                      installed=int(x.done!=co.NONE)))
            for pop,mask in (("visible",v),("whole",np.ones(len(a),bool))):
                row=stream(name,arm,a,d,mask)
                stream_rows.append(dict(pop=pop,layer=layer,**row))
                lag,steps,inst,requests,repeats=access(a,d,mask)
                totals[arm,layer,pop].append((a[mask],lag,steps,inst,requests,repeats))
            if part:
                scenes.append(dict(arm=arm,route=name,**report.scene(folder,a,d,v)))
                if not site and key not in rt.HISTORY:
                    flight=co.motion(name,q,d[v])
                    hits=np.where(q.hit!=0)[0]
                    flight["species"]=" ".join(str(int(t)) for t in q.kind[hits])
                    flight["caught"]=" ".join(str(int(t)) for t in q.hit[hits])
                    flight["hunted_at"]=" ".join(str(r(q.h[j])) for j in hits)
                    play.append(dict(arm=arm,**flight))
                    if key in rt.BIRDS:
                        assert q.hit[120] and q.total[-1]==1 and not (q.id[121:]==q.hit[120]).any()
                    if key=="town":
                        assert list(q.kind[hits])==[2,0]
                    if key=="rest":
                        assert q.tired.any() and not q.tired[-1]
                    if key=="empty":
                        assert q.tired[0] and q.hit.any() and not q.tired[-1]
                    if key=="miss":
                        assert q.tap.any() and not q.hit.any()
                    if key=="pilot":
                        assert max(q.h)>=255.99 and min(q.h)<=2.01
    for (arm,layer,pop),items in totals.items():
        q,lag,steps,inst=[np.concatenate(values) for values in list(zip(*items))[:4]]
        q=q.view(np.recarray)
        counters.append(dict(arm=arm,layer=layer,pop=pop,n=len(q),reads=int((q.started!=co.NONE).sum()),
                             sectors=int(q.bytes.sum())//2048,bytes=int(q.bytes.sum()),
                             evicted=int((q.evicted!=co.NONE).sum()),rereads=sum(t[4] for t in items),
                             reinstall=sum(t[5] for t in items),queue_steps=int((q.queue!=0).sum()),
                             poll_steps=r(steps.mean()),installs=len(inst),invalid=int(q.invalid.sum()),
                             blocked=int(q.blocked.sum()),missing_fauna=int(q.missing.sum())))
        for metric,values in (("install",inst),("poll",lag)):
            timings.append(stats(layer+"-"+pop,arm,metric,values))
    rows=[]
    for (arm,layer,key),pair in groups.items():
        q,t=[np.concatenate(values).view(np.recarray) for values in zip(*pair)]
        if not len(q):
            continue
        result=co.metrics(key,arm,q)
        ticks=t.ticks
        result["over10"]=result["over10"] if layer=="terrain" else ""
        rows.append(dict(layer=layer,**result,active=r(ticks[:,29].mean()),plan=r(ticks[:,28].mean()),
                         grid_ms=r(ticks[:,10].mean()/co.MS),pack_ms=r(ticks[:,11].mean()/co.MS),
                         io_ms=r(ticks[:,8].mean()/co.MS),short=int((ticks[:,29]<ticks[:,28]).sum())))
        if key in ("all","h96","h176","h256","pilot","pan","turns","dive","speed40-q1"):
            for col,metric in ((10,"grid_contact"),(11,"pack"),(8,"service_io")):
                timings.append(stats(layer+"-"+key,arm,metric,ticks[:,col]/co.MS))
        if key in ("all","pan","speed40-q1","turns","dive"):
            print(arm,layer,key,len(q),result["mean_ms"],result["p99_ms"],result["peak_ms"],
                  result["late"],result["lost"],result["over10"],result["mean_ground_tris"])
    for filename,records in [("times",rows),("costs",timings),("stream",counters),("retests",retests),
                             ("routes",stream_rows),("incidents",incidents),("scene",scenes),("play",play)]:
        if records:
            co.csvfile(out/(filename+".csv"),records)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("area","old","kestrel","out"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("--probes-only",action="store_true")
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    sys.path[:0]=[str(args.kestrel/"src"),str(args.old/"Wydanie/src")]
    import compare20 as co, campaign20 as ca, routes21 as rt, report21 as report
    report.MS=co.MS
    probes(args.area,args.out)
    if not args.probes_only:
        campaign(args.area,args.old,args.out)
