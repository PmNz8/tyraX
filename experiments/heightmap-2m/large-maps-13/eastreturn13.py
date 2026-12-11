"""Repeat the 6,464 m optical circuit from the known east border, with a six-second stop on return."""
import gzip
import json
import sys
from lab13 import *
import build13
import observe13
import stream13

ARM = "eastReturnB"
LABEL = "long40-east_10_1_3"

def driver(data):
    text = data.decode()
    for before, after in (
        ("if(route==16){x=21371.5;", "if(route==18){x=32608.;z=7488.;yaw=heading=180.;}\n        if(route==16){x=21371.5;"),
        ("turnTime+=dt;yaw=180*legs+", "turnTime+=dt;yaw=180.+180*legs+"),
        ("if(turnTime>=1.5)", "if(turnTime>=(legs==1?7.5:1.5))"),
        ("heading=yaw=180*legs;vx=legs==1?-v:v;", "heading=yaw=180.+180*legs;vx=legs==1?v:-v;"),
        ("targetX=19449.5+(", "targetX=32608.-("),
        ("targetZ=13324.25;", "targetZ=7488.;"),
        ("std::min(x-19600.,22350.-x)", "std::min(32608.-x-150.,2900.-(32608.-x))"),
    ):
        text = build13.change(text,before,after)
    return text.encode()

def report():
    observe13.run(ARM,LABEL)
    stream=stream13.audit(ARM,LABEL)
    m,_,rows=read(RESULTS/ARM/LABEL)
    rays=json.loads(gzip.decompress((RESULTS/"rays"/ARM/(LABEL+".json.gz")).read_bytes()))
    by_step={image["k"]:image for image in rays}
    turn=next(r["k"] for r in rows if r["legs"]==1)
    back=[r for r in rows if r["legs"]==1 and abs(r["px"]-32608.)<.001 and not r["moved"] and not r["screen"]&1]
    assert len(back)>=340 and all(r["k"] in by_step for r in back)
    stationary=[by_step[r["k"]] for r in back[-256:]]
    before={r["done"] for r in rows[:turn] if r["done"]!=NONE and r["px"]>=32128.}
    reread=[x for x in stream["reread"] if x[0] in before and x[1]<turn<x[2] and rows[x[3]]["px"]>=32128.]
    passed=observe13.summarize(stationary)
    assert reread and not stream["terminal"]["missing"] and not stream["terminal"]["inFlight"]
    shown=[i for i in rays if not i["panel"] and i["k"]>=m["prepare"]]
    result=dict(arm=ARM,label=LABEL,elf=load(RESULTS/ARM/"build.json")["elf"],turn=turn,
        startup=[rows[0]["px"],rows[0]["pz"]],metres=sum(r["moved"] for r in rows),
        totalSteps=len(rows),observed=len(rays),scored=observe13.summarize(shown),returnSteps=[back[0]["k"],back[-1]["k"]],
        observedWithoutGaps=len(back),last256=passed,rereadNearEdge=reread,evictions=sum(r["evicted"]!=NONE for r in rows),
        terminal=stream["terminal"],blocked=sum(bool(r["asked"] and not r["moved"]) for r in rows[m["prepare"]:] if not r["screen"]&1))
    save(RESULTS/"east-return13.json",result)
    print("East return",len(reread),"local pages",passed,flush=True)

if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="build":build13.build(ARM,11,1,1,driver)
        elif job=="run":lab12.launch(ARM,LABEL)
        elif job=="report":report()
        else:raise ValueError(job)
