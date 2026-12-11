"""Join bounded, dual-clock FINISH observations to guest rows and nearby host samples."""
from lab12 import *
from reduce12 import stats,dist,clean
import re,struct,gzip
from collections import Counter
import numpy as np

def decode(path):
    data=path.read_bytes()
    magic,size,n,dropped,total,quarter,one,five=struct.unpack_from("<8I",data)
    assert magic==0x48313246 and size==35*4 and len(data)==32+(n+1)*size
    out=[]
    for j in range(n+1):
        a=struct.unpack_from("<35I",data,32+j*size)
        row=dict(zip("k polls batches longestGap ticks".split(),a[:5]))
        for i,name in enumerate(("sent","quarter","one","five","ready")):
            cpu,bus,gif,vif,dma,csr=a[5+i*6:11+i*6]
            row[name]=dict(cpu=cpu,bus=bus,gif=gif,vif=vif,dma=dma,csr=csr,done=bool(csr&2),
                gifWords=(gif>>24)&31,vifWords=(vif>>24)&31,activePath=(gif>>10)&3,vifDma=bool(dma&256))
        assert row["ready"]["done"]
        row["eeMs"]=row["ticks"]/MS
        row["busMs"]=((row["ready"]["bus"]-row["sent"]["bus"])%2**32)/(MS/2)
        out.append(row)
    return dict(total=total,saved=n,dropped=dropped,overQuarter=quarter,overOne=one,overFive=five),out

def test(path):
    arm,label=path.parent.parts[-2:]
    header,hardware=decode(path)
    m,_,rows=read(path.parent);assert len(rows)==header["total"]
    hostfile=path.parent/"threads.json.gz"
    host=json.loads(gzip.decompress(hostfile.read_bytes())) if hostfile.exists() else None
    marks=[];samples=[];ms=[]
    if host:
        for clock,line in host["markers"]:
            match=re.search(r"\[\s*([\d.,]+)\] H12 mark k=(\d+)",line)
            if match:marks.append((int(match[2]),clock,float(match[1].replace(",","."))))
        samples=host["samples"]
        ms=[1000*(b[0]-a[0]) for a,b in zip(samples,samples[1:])]
    for h in hardware:
        r=rows[h["k"]]
        h["guest"]=dict(step=r["i"],tri=r["tri"],actor=r["actors"],objects=r["decor"],materials=r["materials"],
              inflight=r["inflight"],issued=r["issued"],io=r["start"],installed=r["done"],published=r["new"],
              serviceMs=r["service"]/MS,endMs=r["end"]/MS,intervalMs=r["interval"]/MS,
              drainMs=r["drain"]/MS,clearMs=r["clear"]/MS,requestMs=r["request"]/MS,waitMs=r["finishWait"]/MS)
        assert h["ticks"]<=r["finishWait"]
        if marks:
            j=min(range(len(marks)),key=lambda j:abs(marks[j][0]-h["k"]))
            marker=marks[j];h["nearestHostMarker"]=marker
            if marker[0]==h["k"]:
                h["hostSamplesAtLogDelivery"]=[s for s in samples if abs(s[0]-marker[1])<=.055]
    regular=rows[m["prepare"]:]
    save(RESULTS/"fences"/arm/(label+".json"),dict(counts=header,samples=hardware[:-1],worst=hardware[-1],
         guestPlay={k:dist([[r[k]/MS for r in regular]],2.) for k in ("align","clear","request","finishWait","end","service","interval")},
         host=dict(samples=len(samples),markers=len(marks),sampleIntervalsMs=dist([ms],100) if ms else None,
             callbackSumMs=host["callbackMsSum"] if host else None,callbackMaxMs=host["callbackMsMax"] if host else None)))
    print(arm,label,header,round(hardware[-1]["eeMs"],3),round(hardware[-1]["busMs"],3),flush=True)

if __name__=="__main__":
    for p in sorted(RESULTS.glob("*/*/H12.fence")):test(p)
