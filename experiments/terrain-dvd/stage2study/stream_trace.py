"""Reconcile optical start/completion events for one regular-terrain diagnostic."""
import argparse,csv,gzip,json,struct
from pathlib import Path
import numpy as np
from clock_report import read_frames

def main(a):
    rows=read_frames(a.case/"guest/frames.csv.gz");n=len(rows)
    p=a.case/"guest/payload.bin"
    b=p.read_bytes() if p.exists() else gzip.decompress(p.with_suffix(".bin.gz").read_bytes())
    h=struct.unpack_from("<16I",b);off=64+h[2]*n
    _,_,events,lost,_,m,e,_=struct.unpack_from("<8I",b,off);off+=32+n*m
    assert not lost and e==24
    trace=[struct.unpack_from("<6I",b,off+24*i) for i in range(events)]
    kinds={int(k):sum(1 for ev in trace if ev[1]==k) for k in set(v[1] for v in trace)}
    a.out.mkdir(parents=True,exist_ok=True)
    with gzip.open(a.out/"events.csv.gz","wt",newline="") as out:
        wr=csv.writer(out);wr.writerow("frame kind id generation birth detail".split());wr.writerows(trace)
    # Optical event fields are also written as their raw ABI words, without
    # inferring a physical laser seek or filling a censored terminal read.
    optical=[t for t in trace if t[1] in (8,9)]
    started={};owners={};last=None;seen=set();gaps=[]
    for frame,kind,i,g,birth,detail in trace:
        if kind==11:
            owners[detail]=(i,g)
        if kind==8:
            assert i not in started
            gap=None if last is None else birth-last
            if gap is not None:gaps.append(gap)
            started[i]=dict(sequence=i,startFrame=frame,startTicks=g,lba=birth,sectors=detail,
                            gapFromPreviousEnd=gap,reread=birth in seen)
            last=birth+detail;seen.add(birth)
        if kind==9:
            if i not in started:continue  # synchronous root preload predates this logger
            r=started[i];assert birth==r["lba"]
            r.update(endFrame=frame,doneTicks=g,completedSectors=detail,ioMs=((g-r["startTicks"])&0xffffffff)/294912)
    for i,r in started.items():
        r["node"],r["generation"]=owners.get(i,(None,None))
    with (a.out/"reads.json").open("w") as out:json.dump(list(started.values()),out,indent=2)
    with (a.out/"optical-events.csv").open("w",newline="") as f:
        wr=csv.writer(f);wr.writerow("frame kind id generation birth detail".split());wr.writerows(optical)
    current=[r for r in rows if r["q_ioTicks"]]
    result=dict(rowCount=n,eventTypes=kinds,readBytes=int(rows["q_readBytes"].sum()),used=int(rows["q_usedBytes"].sum()),
        acceptedReads=int(rows["q_realReads"].sum()),endPollCount=len(current),events=len(trace),dropped=lost,
        cumulativeRouteSeconds=float(rows["clock_period"][1:].sum()/294912000),
        observedPageTimesMs=[float(v["q_ioTicks"]/294912) for v in current])
    result.update(loggedStarts=len(started),distinctPages=len(seen),sequential=sum(g==0 for g in gaps),
                  nonsequential=sum(g!=0 for g in gaps),absoluteGapSectors=sum(map(abs,gaps)),
                  byteEfficiency=result["used"]/max(1,result["readBytes"]),
                  observedReadBytesPerGuestSecond=result["readBytes"]/result["cumulativeRouteSeconds"],
                  pendingAtStop=sum("endFrame" not in r for r in started.values()))
    (a.out/"io.json").write_text(json.dumps(result,indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("case",type=Path);p.add_argument("out",type=Path);main(p.parse_args())

