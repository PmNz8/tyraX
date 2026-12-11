"""Split the actual align3D fence sequence and compare the four ELF/ISO combinations."""
from collections import defaultdict
import sys
from lab15 import *
import timing14
import fences12
import compare14

times="control choose io publish bake pack contact begin uv send drain clear request finishWait align terrainRelease modelRelease end service interval".split()
work="k legs px pz x z eye h pitch yaw pressure n count tri kept terrainBags objectBags packets qwords inflight issued busyAfter busy start done evicted missing screen moved decor".split()
def brief(r):
    return {k:r[k] for k in work}|{k:r[k]/MS for k in times}

def run():
    data={};all_events=[];cameras={};old=load(OLD/"results/freshGS14.json")
    historical={};historicalWindows={}
    for arm in ("releaseDisc1","releaseDisc2"):
        path=OLD/"fresh-final-run/results/live"/("nw-40-fresh_10_1_3" if arm.endswith("1") else "nw-40-fresh2_10_1_3")
        _,_,rs=read(path);historical[arm]=[brief(r) for r in rs if not r["screen"]&1 and r["service"]>MS*GAME]
        historicalWindows[arm]=dict(receipt=load(path/"run.json"),raw=digest(path/"H6.bin.gz"),
            events=[dict(k=r["k"],context=[brief(x) for x in rs[max(0,r["k"]-3):r["k"]+4]]) for r in historical[arm]])
    for arm in ("gsHostA","gsHostB"):
        for i in (0,1):
            for rep in (1,2):
                label=f"nw-40-d{i}-r{rep}_10_1_3";folder=RESULTS/arm/label
                m,_,rows=read(folder)
                assert all(r["align"]==r["clear"]+r["request"]+r["finishWait"] for r in rows)
                fences12.test(folder/"H12.fence")
                header,hw=fences12.decode(folder/"H12.fence");assert len(rows)==header["total"]
                timing14.reduce(arm,label)
                visible=[r for r in rows[m["prepare"]:] if not r["screen"]&1]
                clocks=[abs(r["eeMs"]-r["busMs"]) for r in hw]
                split={k:timing14.stats(visible,k,GAME if k in ("service","interval","end") else 2) for k in times}
                late=[r for r in visible if r["service"]>MS*GAME or r["align"]>MS*2]
                key=arm+"/"+label
                events=[]
                def pose(r):return tuple(round(r[k],4) for k in ("px","pz","x","z","eye","h","pitch","yaw"))+(r["legs"],)
                poses=defaultdict(list)
                for r in visible:poses[pose(r)].append((r["k"],r["tri"],r["align"]/MS,r["service"]/MS,r["active"].tobytes()+r["plan"].tobytes()))
                cameras[key]=poses
                for r in late:
                    j=r["k"];context=[brief(x) for x in rows[max(0,j-2):j+3]]
                    samples=[x for x in hw if x["k"]==j]
                    events.append(dict(step=j,context=context,hardware=samples[:1]))
                    all_events.append((key,j,pose(r),r["active"].tobytes()+r["plan"].tobytes(),r["tri"]))
                populations={}
                for name,pop in timing14.populations(rows,m["prepare"]).items():
                    populations[name]=dict(service=timing14.stats(pop,"service",GAME),present=timing14.stats(pop,"interval",1.5*GAME),
                                           finish=timing14.stats(pop,"finishWait",2))
                receipt=load(folder/"run.json")
                data[key]=dict(arm=arm,dvd=i,rep=rep,visible=len(visible),late=len(late),finishOver2=sum(r["finishWait"]>2*MS for r in visible),
                    serviceLate=sum(r["service"]>GAME*MS for r in visible),split=split,populations=populations,events=events,header=header,
                    maxClockDifferenceMs=max(clocks),peakHardware=hw[-1],receipt={k:receipt[k] for k in ("elf","disc","profile","hostfs","flags","config")})
    peers=[]
    for arm,j,pose,geometry,tri in all_events:
        result={}
        for other,values in cameras.items():
            same=values.get(pose,[])
            if not same:continue
            k,t,align,service,g=min(same,key=lambda x:(x[4]!=geometry,abs(x[0]-j)))
            result[other]=dict(k=k,sameGeometry=g==geometry,sameTriangles=t==tri,align=align,service=service)
        peers.append(dict(source=arm,k=j,peers=result))
    overhead={}
    for a,b in (("A14","gsHostA"),("B15","gsHostB")):
        label="speed40-overhead_10_1_3"
        t={arm:timing14.reduce(arm,label)["groups"]["visible"]["service"] for arm in (a,b)}
        overhead[a]=dict(aligned=compare14.aligned(a,b,label),timing=t)
    save(RESULTS/"gs15.json",dict(runs=data,peers=peers,stage14=historical,historicalWindows=historicalWindows,
         historicalSource=digest(OLD/"results/freshGS14.json"),overhead=overhead))
if __name__=="__main__":run()
