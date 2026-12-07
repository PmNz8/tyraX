"""Decode bounded optical observation, canonical surface signatures and hold regressions."""
import argparse,csv,gzip,hashlib,json,struct
from collections import defaultdict, Counter
from pathlib import Path

def read(run):
    result=defaultdict(list)
    p=run/'guest/payload.bin'
    raw=p.read_bytes() if p.exists() else gzip.decompress(p.with_suffix('.bin.gz').read_bytes())
    head=struct.unpack_from('<16I',raw)
    n=head[3];ofs=64+n*head[2]
    magic,n2,count,drop,cap,size,es,_=struct.unpack_from('<8I',raw,ofs)
    assert magic==0x31544451 and n==n2 and not drop and es==24
    start=ofs+32+n*size
    for f,k,a,b,c,d in struct.iter_unpack('<6I',raw[start:]):result[f].append((k,a,b,c,d))
    w=size//5
    def mask(f,i):
        at=ofs+32+f*size+i*w
        bits=int.from_bytes(raw[at:at+w],'little');ids=[]
        while bits:
            bit=bits&-bits;ids.append(bit.bit_length()-1);bits^=bit
        return ids
    return n,result,mask

def main(run,out,index):
    n,events,mask=read(run)
    out.mkdir(exist_ok=True,parents=True)
    nodes=index.read_bytes()
    source=lambda i: struct.unpack_from('<2I',nodes,32+i*80+72)
    versions={0:0}; reservations={}; named=None; frames=[]; witnesses=[]
    for f in range(n):
        for k,a,b,c,d in events[f]:
            if k in (4,10):versions[a]=d&15
            if k==1:reservations[a]=(d>>4,d&15)
            if k==52:named=(a,b)
            if k==53 and named and named[0]==a:named=None
        leaves=mask(f,2)
        raw=b''.join(struct.pack('<4I',i,versions[i],*source(i)) for i in leaves)
        sig=hashlib.sha256(raw).hexdigest()
        queued=mask(f,4)
        requestWords=[(i,*reservations[i]) for i in queued]
        requestContent=b''.join(struct.pack('<3I',*v) for v in requestWords)
        if named:requestContent+=struct.pack('<3I',0xffffffff,*named)
        req=hashlib.sha256(requestContent).hexdigest()
        frames.append((f,len(leaves),sig,req,len(queued)))
        if any(40<=ev[0]<=47 for ev in events[f]):
            parts=defaultdict(list)
            for k,a,b,c,d in events[f]:parts[k].append([a,b,c,d])
            view=[a[1] for a in sorted(parts[43])]
            witness=dict(frame=f,branches=parts[42],options=parts[40],cost=parts[41],viewWords=view,
                slots=parts[44],handles=parts[45],frameState=parts[46],variants=parts[47],after=[[i,versions[i]] for i in leaves],afterHash=sig)
            witnesses.append(witness)
    with gzip.open(out/'signatures.csv.gz','wt',newline='') as h:
        wr=csv.writer(h);wr.writerow(['frame','leaves','surfaceSHA256','queuedVariantGroupAndFundedTargetSHA256','queuedNodes']);wr.writerows(frames)
    if witnesses:(out/'witness.json').write_text(json.dumps(witnesses,indent=2))
    stop=frames[1320:min(n,1920)];last=stop[-120:]
    summary=dict(frames=n,holdFrames=len(stop),distinctHold=len(set(r[2] for r in stop)),final120=len(set(r[2] for r in last)),
        changesFinal120=sum(a[2]!=b[2] for a,b in zip(last,last[1:])),resumedChanges=sum(a[2]!=b[2] for a,b in zip(frames[1919:],frames[1920:])))
    print(json.dumps(summary))
    (out/'hold.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('run','out','index'):p.add_argument(k,type=Path)
    a=p.parse_args();main(a.run,a.out,a.index)
