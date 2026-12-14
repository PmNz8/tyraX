"""Report one paired flight campaign using Merlin's retained diagnostic output."""
import argparse
from collections import defaultdict, Counter
from pathlib import Path
import re
import sys
import numpy as np
from routes23 import cases, paths

SOUND = np.dtype([(s,"<u4") for s in
                  "cycles delay ops cues keys voices busy errors drops queued checks quiet".split()]
                 +[(s,"<f4") for s in "air silk wood town".split()])
CUT = {"wallwood-q1":785, "spokes-q1":799}


def aggregate(co, m, name, arm, q, sound=None):
    orig=co.metrics(name,arm,q)
    row={k:orig[k] for k in ("sample","version","n","mean_ms","p95_ms","p99_ms","peak_ms",
          "late","lost","reads","installed","bytes","evicted","held","blocked","invalid","heap_B",
          "gs_B","mean_ground_tris","max_animals","fauna_queries_missing")}
    if sound is not None:
        cost=sound.cycles/co.MS
        row.update(audio_ms=m.r(cost.mean()),audio_p95=m.r(np.percentile(cost,95)),
                   audio_p99=m.r(np.percentile(cost,99)),audio_peak=m.r(cost.max()))
    else:
        row.update(audio_ms="",audio_p95="",audio_p99="",audio_peak="")
    return row


def sounds(m,co,key,x,labels,q):
    cues=Counter()
    for val in x.cues[x.cues>0]:
        while val:
            cues[labels[(int(val)&255)-1]]+=1
            val=int(val)>>8
    for v in x.keys:
        assert int(v)&127==0 and int(v)<(1<<18)
    hits=cues["CatchHigh"]+cues["CatchLow"]
    wings=sum(cues["Stroke"+str(i)] for i in range(5))
    # Catch confirmation belongs to the exact consume frame, even when
    # a buffered Cross press reached its target later.
    indices={labels.index("CatchLow")+1,labels.index("CatchHigh")+1}
    mask=np.logical_or.reduce([np.isin((x.cues>>n)&255,list(indices)) for n in (0,8,16)])
    assert np.array_equal(mask,q.hit!=0) and hits==int(np.count_nonzero(q.hit))
    assert wings==sum(cues["Sail"+str(i)] for i in range(4))
    assert max(x.ops)<=15 and 7<=max(x.voices)<=18
    assert x.checks[-1]>0 and not x.errors[-1] and not x.quiet[-1]
    rt=x.delay[x.delay>0]/co.MS
    return dict(route=key,n=len(q),rpc=int(np.count_nonzero(x.ops)),
                ops=int(x.ops.sum()),max_ops=int(max(x.ops)),mean_voice_bound=m.r(x.voices.mean()),
                peak_voice_bound=int(max(x.voices)),ack_ms=m.r(rt.mean()),
                ack_p99=m.r(np.percentile(rt,99)),ack_peak=m.r(rt.max()),busy=int(x.busy[-1]),
                errors=int(x.errors[-1]),dropped=int(x.drops[-1]),deferred=int(x.queued[-1]),
                envelope_checks=int(x.checks[-1]),silent=int(x.quiet[-1]),
                strokes=wings,land=cues["Land"],launch=cues["Launch"],catches=hits,
                cues=" ".join(f"{k}={v}" for k,v in sorted(cues.items())))


def report(args):
    rush,talon,kestrel,cirrus,merlin=paths(args.project)
    sys.path[:0]=[str(root/"src") for root in (merlin,cirrus,kestrel,talon)]
    import compare20 as co, results22 as m, campaign20 as ca, routes21 as rt, routes22 as old
    m.co=co
    header=args.area/"build"/args.arm/"src/bank23.hpp"
    if not header.is_file():
        header=Path(__file__).with_name("bank")/"bank23.hpp"
    labels=re.findall(r"\}, // (\w+)",header.read_text(encoding="utf-8"))
    root=args.area/"runs"/args.arm
    sectors=defaultdict(list)
    groups=defaultdict(list)
    signals,incidents,flights,detail=[],[],[],[]
    keys=[key for key,_,_ in cases(rt,ca,old)]
    keys+=[key for key in rt.HISTORY if not key.endswith("-ground")]
    for key in keys:
        src=merlin.parent/"runs"
        base=src/("Fix" if (src/"Fix"/key/"H6.done").exists() else "D51")/key
        new=root/key
        for f in ("H6.cfg","T19.cfg"):
            if (base/f).is_file():
                assert (base/f).read_text().split()==(new/f).read_text().split(),key
        pair=[]
        for side,folder in (("Merlin",base),("Lark",new)):
            a,d,v=m.read_trace(folder)
            assert not (a.invalid|a.blocked|a.overflow|a.limit).any()
            assert a.h.max()<=256 and a.speed.max()<=40.001
            x=None
            if side=="Lark":
                x=np.fromfile(new/"H23.bin",SOUND).view(np.recarray)
                assert len(x)==len(a)
            if key in CUT:
                assert v.sum()>=CUT[key]
                v[np.flatnonzero(v)[CUT[key]:]]=False
            q=a[v]
            pair.append(q)
            data=x[v] if x is not None else None
            if data is not None:
                signals.append(sounds(m,co,key,data,labels,q))
            detail.append(aggregate(co,m,key,side,q,data))
            label="long" if key=="low-bend" else "paired"
            groups[label,side].append((q,data))
            if key in CUT:
                groups["turns",side].append((q,data))
            if key.startswith(tuple(rt.VIEWS)):
                pan=abs(q.pan)>15
                groups["camera",side].append((q[pan],data[pan] if data is not None else None))
            lag,steps,install,repeat,_=m.access(a,d,v)
            t=d.ticks[v]
            sectors[label,side].append((lag,steps,install,repeat,int((t[:,28]>t[:,29]).sum())))
            for j in np.flatnonzero((q.service>co.MS*co.G)|(q.interval>=1.5*co.MS*co.G)):
                u=q[j]
                incidents.append(dict(version=side,route=key,step=int(u.step),h=m.r(u.h),
                    service_ms=m.r(u.service/co.MS),interval_ms=m.r(u.interval/co.MS),
                    align_ms=m.r(u.align/co.MS),read=int(u.started!=co.NONE),
                    install=int(u.done!=co.NONE),audio_ms=m.r(data.cycles[j]/co.MS) if data is not None else ""))
        left,right=pair
        assert len(left)==len(right),key
        assert np.array_equal(left.hit,right.hit) and np.array_equal(left.tired,right.tired),key
        flights.append(dict(route=key,n=len(right),vmax=m.r(max(right.speed)),hmax=m.r(max(right.h)),
                         min_h=m.r(min(right.h)),changes=int(np.count_nonzero(np.diff(right.mode))),
                         air_changes=int(np.count_nonzero(np.diff(right.mode==0))),
                         hit=int(np.count_nonzero(right.hit)),tired=int(right.tired.sum()),
                         max_position_delta=m.r(np.hypot(left.px-right.px,left.pz-right.pz).max()),
                         max_energy_delta=m.r(abs(left.energy-right.energy).max()),
                         max_height_delta=m.r(abs(left.h-right.h).max()),
                         mode_differences=int((left.mode!=right.mode).sum()),
                         max_camera_delta=m.r(abs(left.orbit-right.orbit).max())))
    for side in ("Merlin","Lark"):
        groups["combined",side]=groups["paired",side]+groups["long",side]
    rows,stream=[],[]
    for (name,arm),blocks in groups.items():
        q=np.concatenate([a for a,_ in blocks]).view(np.recarray)
        x=None
        if arm=="Lark":
            x=np.concatenate([b for _,b in blocks]).view(np.recarray)
        rows.append(aggregate(co,m,name,arm,q,x))
        row=rows[-1]
        print(*list(row.values())[:9],row["audio_ms"])
        if (name,arm) in sectors:
            lag,steps,install,repeat,gap=zip(*sectors[name,arm])
            lag=np.concatenate(lag)
            stream.append(dict(sample=name,version=arm,requests=row["reads"],sectors=row["bytes"]//2048,
                     installed=row["installed"],repeated=sum(repeat),poll_steps=m.r(np.concatenate(steps).mean()),
                     poll_ms=m.r(lag.mean()),poll_p99_ms=m.r(np.percentile(lag,99)),peak_ms=m.r(lag.max()),
                     install_ms=m.r(np.concatenate(install).mean()),demand_short=sum(gap),
                     waiting=int(np.count_nonzero(q.queue)),invalid=row["invalid"],blocked=row["blocked"]))
    args.out.mkdir(exist_ok=True,parents=True)
    if all((root/t/"H6.done").exists() for t in ("wait-prefix","paced-prefix")):
        checks=[]
        for tag in ("low-bend","wait-prefix","paced-prefix"):
            folder=root/tag
            a=co.read(folder)
            x=np.fromfile(folder/"H23.bin",SOUND).view(np.recarray)
            window=a[(a.command>=0)&(a.command<1470)]
            o=co.metrics(tag,"Lark",window)
            for cmd in (604,1434):
                j,=np.flatnonzero(a.command==cmd)
                checks.append(dict(trace=tag,steps=len(window),peak=o["peak_ms"],late=o["late"],lost=o["lost"],
                    step=int(j),command=cmd,service_ms=m.r(a.service[j]/co.MS),interval_ms=m.r(a.interval[j]/co.MS),
                    align_ms=m.r(a.align[j]/co.MS),audio_ms=m.r(x.cycles[j]/co.MS),ack_ms=m.r(x.delay[j]/co.MS),
                    new_voices=int(x.keys[j]).bit_count()))
        co.csvfile(args.out/"prefix.csv",checks)
    for name,items in (("cost",rows),("routes",detail),("audio",signals),("stream",stream),
                       ("events",incidents),("flight",flights)):
        if items:
            co.csvfile(args.out/(name+".csv"),items)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("project","area","out"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("arm",nargs="?",default="Trace")
    report(p.parse_args())
