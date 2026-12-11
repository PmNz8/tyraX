"""Evaluate the eight historical east cameras, page-level return and moving-surface evidence."""
import gzip
import json
from lab14 import *
import observe13
import screen13
import stream13
from quality7 import q

def freeze():
    src=Path(os.environ["H2ROOT"])/"Etap13/praca/results/A12/border-q_10_1_3"
    _,_,rows=read(src)
    keys="px pz x z eye h yaw pitch vx vz nx nz".split()
    fixed=dict(source=digest(src/"H6.bin.gz"),firstVisible=next(r["k"] for r in rows if not r["screen"]&1),
        frames=[dict(k=k,**{v:rows[k][v] for v in keys}) for k in (49,95,215,395,485,755,845,999)])
    save(RESULTS/"fixed-input14.json",fixed)
def original(arm):
    fixed=load(RESULTS/"fixed-input14.json")
    _,_,rows=read(RESULTS/arm/"border-q1_10_1_3")
    reveal=next(r["k"] for r in rows if not r["screen"]&1)
    sim=q.host(base.lab.SRC,base.lab.HOST)
    result=[]
    for f in fixed["frames"]:
        k=min(len(rows)-1,reveal+f["k"]-fixed["firstVisible"]);r=rows[k]
        assert all(abs(r[v]-f[v])<.0001 for v in ("px","pz","h","yaw","pitch"))
        forced=dict(r,**{v:f[v] for v in "x z eye h yaw pitch vx vz nx nz".split()})
        c=screen13.reconstruct(sim,forced,r["plan"],r["active"]);slots={}
        for row in rows[:k+1]:
            if row["done"]!=NONE:slots[row["slot"]]=q.triple(row["done"])
        sim.media.cache=set(slots.values());forced["pressure"]=c[2]
        result.append(dict(frozen=f["k"],actual=k,pose=f,tri=int(c[0]),r48=observe13.score(sim,forced,48,True),
                           r144=observe13.score(sim,forced,144,False)))
    save(RESULTS/"fixed14"/(arm+".json"),result)
def edge(arm):
    name="long40-east_10_1_3";m,_,rows=read(RESULTS/arm/name)
    rayfile=RESULTS/"rays"/arm/(name+".json.gz")
    rays=json.loads(gzip.decompress(rayfile.read_bytes()));byk={r["k"]:r for r in rays}
    stream=stream13.audit(arm,name);turn=next(r["k"] for r in rows if r["legs"]==1)
    back=[r for r in rows if r["legs"]==1 and abs(r["px"]-32608.)<.001 and not r["moved"] and not r["screen"]&1]
    assert len(back)>=340 and all(r["k"] in byk for r in back)
    assert [r["k"] for r in back[-256:]]==list(range(back[-1]["k"]-255,back[-1]["k"]+1))
    local={r["done"] for r in rows[:turn] if r["done"]!=NONE and r["px"]>=32128.}
    reread=[x for x in stream["reread"] if x[0] in local and x[1]<turn<x[2] and rows[x[3]]["px"]>=32128.]
    assert reread and not stream["terminal"]["missing"] and not stream["terminal"]["inFlight"]
    result=dict(total=len(rows),cuts=len(rays),metres=sum(r["moved"] for r in rows),turn=turn,returned=[back[0]["k"],back[-1]["k"]],
                last256=observe13.summarize([byk[r["k"]] for r in back[-256:]]),rereads=reread,terminal=stream["terminal"])
    save(RESULTS/"east14"/(arm+".json"),result)

def motion():
    import motion12
    for arm,label in [("A13","nw-40-q1_10_1_3"),("B14","nw-40-q1_10_1_3"),("finalLive","nw-40-q1_10_1_3")]+[
            (arm,name+"-q1_10_1_3") for name in CASES for arm in ("A13x","B14x","finalX")]+[
            (arm,"interiorband-q1_10_1_3") for arm in ("interiorA","repairX","finalX")]:
        out=RESULTS/"motion"/arm/(label+".json")
        if not out.exists():motion12.test(arm,label)
if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="freeze":freeze()
        elif job=="fixed":
            for a in ("A13","B14"):original(a)
        elif job=="return":
            for a in ("eastReturnA","eastReturnB"):edge(a)
        elif job=="motion":motion()
