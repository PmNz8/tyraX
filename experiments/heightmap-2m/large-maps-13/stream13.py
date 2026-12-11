"""Join required physical sources at failed rays to in-guest demand and slot lifetimes."""
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path
from lab13 import *
from metrics7 import bank

def audit(arm,name):
    folder=RESULTS/arm/name
    _,_,rows=read(folder)
    path=RESULTS/"rays"/arm/(name+".json.gz")
    images={o["k"]:o for o in json.loads(gzip.decompress(path.read_bytes()))} if path.exists() else {}
    slots={};removed={};ordered={};reading={};loaded={};first={};first_public={}
    prior_busy=NONE;previous_need={};previous_want={};total=Counter();classes=Counter()
    returns=[];events=[];longest=None;maxWait=0;worst={};exposure=Counter();missingExamples=[]
    completed=set();actual_read=0;issued=0;arrived=0
    for r in rows:
        k=r["k"];start=r["start"];done=r["done"];victim=r["evicted"]
        if start!=NONE:
            total["issues"]+=1;issued+=r["bytes"];reading[start]=[k,r["bytes"]]
            assert r["bytes"] in (18432,20480)
        if done!=NONE:
            assert slots.get(r["slot"],NONE)==victim and r["slot"]<51
            if victim!=NONE:removed[victim]=k
            if done in removed and done not in slots.values():
                returns.append([done,removed[done],reading[done][0],k,r["slot"],r["generation"]])
            slots[r["slot"]]=done;loaded[done]=k;completed.add(done)
            issue,bytes_=reading[done];arrived+=bytes_
            total["installs"]+=1
        if prior_busy!=NONE and (done!=NONE or r["late"] or r["invalid"] or r["blocked"] and r["observed"]):
            if prior_busy in reading and r["observed"]:actual_read+=reading[prior_busy][1]
        if r["late"]:assert done==NONE
        if done!=NONE or start!=NONE or r["cancel"] or r["invalid"] or r["late"]:
            events.append([k,start,done,r["slot"],victim,r["generation"],r["cancel"],r["invalid"],r["late"],r["bytes"]])
        total["cancel"]+=r["cancel"];total["late"]+=r["late"];total["invalid"]+=r["invalid"];total["blocked"]+=r["blocked"]
        if r["busy"]!=NONE:total["busyFrames"]+=1
        prior_busy=r["busy"]
        if "plan" not in r:continue
        desired={bank(int(v)) for v in r["plan"][:,0]}
        published={bank(int(v)) for v in r["active"][:,0]}
        want=set(map(int,r["want"]));resident=set(slots.values())
        assert desired<=want and published<=resident and len(resident)==r["resident"]<=51
        assert all((u>>12&4095)<(256>>(u>>24)) and (u&4095)<(256>>(u>>24)) for u in want)
        ages={u:previous_want.get(u,k) for u in want-resident}
        if ages:maxWait=max(maxWait,k-min(ages.values()))
        previous_want=ages
        for u in want:ordered.setdefault(u,k)
        for u in published:first_public.setdefault(u,k)
        relevant={}
        if k in images:
            o=images[k]
            for token,num in o["sources"]:
                level=token>>24;px=(token>>12)&4095;pz=token&4095
                providers=[(l<<24)|((px>>l)<<12)|(pz>>l) for l in range(level+1)]
                assert not resident.intersection(providers)
                since=previous_need.get(token,k);relevant[token]=since
                key=("reading" if r["busy"] in providers else "queued" if want.intersection(providers) else
                    "previouslyEvicted" if any(u in removed for u in providers) else
                    "previouslyRequested" if any(u in ordered for u in providers) else "neverRequested")
                if not o["panel"]:
                    classes[key]+=num
                    exposure["selected" if desired.intersection(providers) else "outsidePlan"]+=num
                if longest is None or k-since>longest["updates"]:
                    longest=dict(updates=k-since,first=since,k=k,providers=providers,count=num,state=key,panel=o["panel"])
                if k in (49,95,215,395,485,755,845,999) or not o["panel"] and key not in worst:
                    worst[key]=k
                    missingExamples.append([k,providers,num,key,sorted(desired.intersection(providers)),sorted(want.intersection(providers)),since])
            previous_need=relevant
    latencies=[]
    for u,k in ordered.items():
        starts=[e[0] for e in events if e[1]==u]
        arrivals=[e[0] for e in events if e[2]==u]
        latencies.append([u,k,starts[0] if starts else None,arrivals[0] if arrivals else None,first_public.get(u)])
    result=dict(meta="Times are zero-based update indices. A requested data page has 16,960 payload bytes. Optical bytes include sector padding.",
        stats=dict(total),bytesIssued=issued,bytesAtCompletedPoll=actual_read,bytesInstalled=arrived,bytesRequestedPayload=16960*total["issues"],
        longestUnmetWant=maxWait,longestSourceNeed=longest,visibleMissingRays=dict(classes),visiblePlan=dict(exposure),
        maxWaiting=max(r["missing"] for r in rows),maxSlots=max(r["resident"] for r in rows),
        terminal=dict(missing=rows[-1]["missing"],inFlight=rows[-1]["busy"]!=NONE),
        reread=returns,events=events,firstDemandIssueInstallPublish=latencies,missingExamples=missingExamples)
    save(RESULTS/"stream13"/arm/(name+".json"),result)
    return result

def boundaries():
    src=Path(os.environ["H2SRC"])
    master=np.memmap(src/"gen/H2-32768.f32","<f4","r",shape=(16385,16385))
    pages=np.memmap(src/"pages64.bin","u1","r")
    info=load(src/"pages.json")["64"]["levels"]
    tests=[]
    for entry in info:
        l=entry["level"];size=entry["dim"];stride=entry["stride"]
        edge={(a,b) for i in range(size) for a,b in [(0,i),(size-1,i),(i,0),(i,size-1)]}
        for x,z in edge:
            p=entry["offset"]+(z*size+x)*stride
            key,version=struct.unpack_from("<II",pages,p+8)
            assert key==(l<<24)|(z<<12)|x and version==1
            grid=np.frombuffer(pages,"<f4",4225,p+16).reshape(65,65)
            step=1<<l
            sample=master[z*64*step:(z+1)*64*step+1:step,x*64*step:(x+1)*64*step+1:step]
            assert np.array_equal(grid,sample)
        tests.append(dict(level=l,requestedPages=len(edge),samples=len(edge)*4225))
    save(RESULTS/"endpoints.json",dict(levels=tests,first=float(master[0,0]),last=float(master[-1,-1]),width=master.shape[1]))
if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="endpoints":boundaries()
        else:
            arm,*names=job.split(":")
            for name in names:audit(arm,name)

