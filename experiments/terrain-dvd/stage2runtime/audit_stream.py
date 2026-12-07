"""Verify every reported post-publish cut, transition mask, generation and actual submitted cost."""
from pathlib import Path
import argparse
import csv
import gzip
import json
import struct
from collections import Counter,defaultdict
import re
import numpy as np

def box(id):
    x=z=level=0
    while id:
        id,q=divmod(id-1,4)
        x|=(q&1)<<level;z|=(q>>1)<<level;level+=1
    s=32>>level
    return x*s,z*s,s

def bits(mask):
    while mask:
        low=mask&-mask
        yield low.bit_length()-1
        mask^=low

def masks_for(ids):
    grid=np.full((32,32),-1)
    for i in ids:
        x,z,s=box(i);region=grid[z:z+s,x:x+s]
        assert np.all(region<0)
        region[:]=i
    assert np.all(grid>=0)
    masks={}
    for i in ids:
        x,z,s=box(i);m=0
        for bit,neighbors in ((1,grid[z:z+s,x-1] if x else []),
            (2,grid[z:z+s,x+s] if x+s<32 else []),
            (4,grid[z-1,x:x+s] if z else []),(8,grid[z+s,x:x+s] if z+s<32 else [])):
            for neighbor in set(neighbors):
                size=box(int(neighbor))[2];assert s<=2*size and size<=2*s
                if size>s:m|=bit
        masks[i]=m
    return masks

def quant(v):
    if not v:return {"n":0}
    p=np.percentile(v,(50,95,99,100))
    return dict(n=len(v),p50=p[0],p95=p[1],p99=p[2],max=p[3])

def analyze(case,table):
    guest=case/"guest"
    if (guest/"payload.bin").exists(): blob=(guest/"payload.bin").read_bytes()
    else:
        with gzip.open(guest/"payload.bin.gz","rb") as f:blob=f.read()
    _,_,stride,frames=struct.unpack_from("<4I",blob)
    if 64+stride*frames==len(blob):return
    with gzip.open(guest/"frames.csv.gz","rt") as f:rows=list(csv.DictReader(f))
    start=64+stride*frames
    magic,cap,n,lost,_,maskbytes,eventbytes,_=struct.unpack_from("<8I",blob,start)
    assert (magic,cap,lost,maskbytes,eventbytes)==(0x31544451,frames,0,860,24)
    start+=32
    events=defaultdict(list)
    for j in range(n):
        tup=struct.unpack_from("<6I",blob,start+frames*860+j*24)
        events[tup[0]].append(tup[1:])
    cfg=list(map(int,(case/"QTEST.CFG").read_text().split()))
    strip=cfg[11]
    pattern={(int(m),int(kind=="strip")):tuple(map(int,(recs,tri,pk))) for kind,m,recs,tri,pk in
       re.findall(r"\{(list|strip)16_(\d+), (\d+), (\d+), (\d+)\}",table.read_text())}
    active={}; publishedGen={}; req={}; runs=[]; required={}; demand=[]; io={}; kinds=Counter()
    acquired={};ready={};groups=[]
    reacquired=0
    prev=None; coarse=0; potential=0; stale={};ages=[];cycles=0;prevTime=0
    csvrows=[]
    for frame,row in enumerate(rows):
        ends=prevTime+int(row["clock_period"])/294912
        five=[int.from_bytes(blob[start+frame*860+j*172:start+frame*860+(j+1)*172],"little") for j in range(5)]
        desired=set(bits(five[0]));pub=set(bits(five[2]));draw=set(bits(five[3]))
        committed=defaultdict(list)
        for kind,id,gen,birth,detail in events[frame]:
            kinds[kind]+=1
            csvrows.append((frame,kind,id,gen,birth,detail))
            key=id,gen
            if kind==1:
                acquired[key]=frame
                if key in active:
                    # A reservation can release an unpublished cached variant on partial
                    # allocation failure, then acquire its still-valid generation again.
                    old=active.pop(key)
                    old["supersededByReservation"]=frame
                    runs.append(old)
                    reacquired+=1
                active[key]={"node":id,"generation":gen,"mask":detail&15,"request":frame}
            if kind in (2,3) and key in active:
                active[key][{2:"read",3:"ready"}[kind]]=frame
            if kind==3:ready[key]=frame
            if kind==4:
                committed[detail>>4].append(key)
                publishedGen[id]=(gen,detail&15)
                if key in active:
                    r=active.pop(key);r["publish"]=frame;runs.append(r);req[key]=r
            if kind==5 and key in req:req.pop(key)["submit"]=frame
            if kind==6 and key in active:
                r=active.pop(key);r["cancel"]=frame;runs.append(r)
            if kind==8:io[id]=dict(start=frame,lsn=birth,sectors=detail,ticks=gen)
            if kind==9 and id in io: io[id].update(end=frame,error=detail==0,ms=((gen-io[id]["ticks"])%2**32)/294912)
            if kind==10:publishedGen[id]=(gen,detail)
        for parent,keys in committed.items():
            # A ready cache hit emits no new readiness event. All reservations
            # of the committing transaction are acquired in the same frame.
            starts={acquired[k] for k in keys}
            assert len(starts)==1,(frame,parent,starts)
            begin=starts.pop()
            groupReady=max(max(begin,ready.get(k,begin)) for k in keys)
            assert begin<=groupReady<=frame
            groups.append(dict(parent=parent,admitted=begin,groupReady=groupReady,publish=frame,variants=keys))
        if prev!=five[2]:
            masks=masks_for(pub)
            for i,m in masks.items():assert publishedGen[i][1]==m,(frame,i,m,publishedGen[i])
            prev=five[2];cycles+=1
        assert draw<=pub
        sums=[sum(pattern[masks[i],strip][k] for i in draw) for k in range(3)]
        assert sums==[int(row[k]) for k in ("q_records","clock_stride1","clock_stride2")],(frame,sums)
        for id in list(required):
            if id not in desired:
                r=required.pop(id);r["ended"]=frame;demand.append(r)
        for i in desired:
            r=required.setdefault(i,dict(id=i,recognized=frame))
            if i in draw:r.setdefault("submitted",frame)
        # Conservative potential footprint: desired node whose drawn ancestor is coarser.
        curr=set()
        for i in desired:
            j=i
            while j and j not in draw:j=(j-1)//4
            if j in draw:
                potential+=1
                if j!=i:curr.add(i)
        coarse+=len(curr)
        for i in list(stale):
            if i not in curr:
                f,t=stale.pop(i);ages.append((frame-f,ends-t))
        for i in curr:stale.setdefault(i,(frame,ends))
        prevTime=ends
    desires=demand+list(required.values())
    reqIntervals={}
    for a,b in (("request","read"),("read","ready"),("ready","publish"),("publish","submit"),("request","cancel")):
        pairs=[(e[a],e[b]) for e in runs+list(active.values()) if a in e and b in e and e[b]>=e[a]]
        ends=np.cumsum([int(row["clock_period"]) for row in rows])/294912
        reqIntervals[a+"To"+b]={"frames":quant([end-begin for begin,end in pairs]),
            "guestMs":quant([ends[end]-ends[begin] for begin,end in pairs]),
            "sameFrame":sum(begin==end for begin,end in pairs)}
    reads=list(io.values())
    deltas=[right["lsn"]-(left["lsn"]+left["sectors"]) for left,right in zip(reads,reads[1:])]
    summary=dict(frames=frames,verifiedCuts=cycles,allCover=True,balanced=True,allSubmittedCostsMatch=True,
       potential=potential,coarser=coarse,completeStaleFrames=quant([a for a,_ in ages]),
       completeStaleMs=quant([a for _,a in ages]),completeOver={str(x):sum(a>x for a,_ in ages) for x in (6,12,30)},
       censored=len(stale),events=dict(kinds),unresolvedReservations=len(active),
       supersededReservations=reacquired,
       completeOrCensoredDesires=len(desires),revokedUnmatched=sum("ended" in e and "submitted" not in e for e in desires),
       openUnmatched=sum("ended" not in e and "submitted" not in e for e in desires),admissionIntervals=reqIntervals,
       timedReads=len(reads),sequential=sum(d==0 for d in deltas),nonsequential=sum(d!=0 for d in deltas),
       completeGroups=len(groups),admissionToGroupReadyFrames=quant([g["groupReady"]-g["admitted"] for g in groups]),
       admissionToGroupReadyGuestMs=quant([ends[g["groupReady"]]-ends[g["admitted"]] for g in groups]),
       repeatPages=len(reads)-len(set(r["lsn"] for r in reads)),endToStartSectorSum=sum(map(abs,deltas)),
       admittedToSubmitFrames=quant([a["submit"]-a["request"] for a in runs if "submit" in a]),
       demandToSubmitFrames=quant([a["submitted"]-a["recognized"] for a in demand+list(required.values()) if "submitted" in a]),
       ioLatencyMs=quant([a["ms"] for a in io.values() if "ms" in a]),
       visibleProxy="Desired node covered by any actual submitted ancestor footprint")
    root=case/"derived";root.mkdir(exist_ok=True)
    (root/"stream.json").write_text(json.dumps(summary,indent=2))
    with gzip.open(root/"events.csv.gz","wt",newline="") as f:
        w=csv.writer(f);w.writerow(["frame","kind","id","generation_or_ticks","birth_or_lba","detail"]);w.writerows(csvrows)
    with gzip.open(root/"lifetimes.json.gz","wt") as f:json.dump(dict(admissions=runs,unresolved=list(active.values()),optical=io,demand=demand+list(required.values()),committedGroups=groups),f,separators=(",",":"))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("case",type=Path);p.add_argument("table",type=Path)
    a=p.parse_args();analyze(a.case,a.table)

