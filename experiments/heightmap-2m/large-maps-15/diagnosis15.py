"""Summarize what the crossover and raw controller inputs actually locate."""
from collections import Counter
import gzip
import json
from lab15 import *

def gs():
    source=load(RESULTS/"gs15.json");cells={};events=[]
    for key,r in source["runs"].items():
        name=r["arm"]+"/"+("DVD-B15" if r["dvd"] else "DVD-A14")
        c=cells.setdefault(name,dict(starts=0,frames=0,overBudget=0,lost=0,over2msFinish=0,maxFinish=0,maxService=0))
        c["starts"]+=1;c["frames"]+=r["visible"];c["overBudget"]+=r["serviceLate"];c["lost"]+=r["split"]["service"]["lost"]
        c["over2msFinish"]+=r["finishOver2"];c["maxFinish"]=max(c["maxFinish"],r["split"]["finishWait"]["peak"]);c["maxService"]=max(c["maxService"],r["split"]["service"]["peak"])
        for event in r["events"]:
            j=event["step"];x=next(x for x in event["context"] if x["k"]==j)
            matched=next(v["peers"] for v in source["peers"] if v["source"]==key and v["k"]==j)
            hw=event["hardware"];h=hw[0] if hw else None
            eventHost=load(RESULTS/"fences"/key.split("/")[0]/(key.split("/")[1]+".json"))
            local=next((v for v in eventHost["samples"]+[eventHost["worst"]] if v["k"]==j),{})
            others=[v for k,v in matched.items() if k!=key and v["sameGeometry"] and v["sameTriangles"]]
            events.append(dict(id=key,k=j,service=x["service"],clear=x["clear"],request=x["request"],finish=x["finishWait"],align=x["align"],drain=x["drain"],
               end=x["end"],interval=x["interval"],pack=x["pack"],issued=x["start"]!=NONE,installed=x["done"]!=NONE,dvdInFlight=x["busy"]!=NONE,
               vifPendingAtDrain=x["inflight"],tri=x["tri"],
               matchedOtherStarts=len(others),peerAlignMs=[v["align"] for v in others],EEms=h["eeMs"] if h else None,busMs=h["busMs"] if h else None,
               polls=h["polls"] if h else None,GIFsent=h["sent"] if h else None,at1ms=h["one"] if h and h["eeMs"]>=1 else None,
               at5ms=h["five"] if h and h["eeMs"]>=5 else None,ready=h["ready"] if h else None,hostMarker=local.get("nearestHostMarker"),
               nearbyHostSamples=len(local.get("hostSamplesAtLogDelivery",[]))))
    for c in cells.values():assert c["starts"]==2
    old=[x for rr in source["stage14"].values() for x in rr]
    assert len(old)==5
    hosts=[load(p)["host"] for p in (RESULTS/"fences").glob("gsHost*/*.json") if "-d" in p.name]
    save(RESULTS/"summary-gs15.json",dict(cells=cells,events=events,historical=dict(events=old,visible=7874,lost=8),hostSampling=hosts,
       largestDualClockDifference=max(r["maxClockDifferenceMs"] for r in source["runs"].values()),ordinaryPeriod=GAME))
def input_result():
    raw=load(RESULTS/"controller15.json");s=load(RESULTS/"controller-summary15.json");groups=s["groups"];rows=raw["samples"]
    segments={}
    for phase in groups:
        g=[r for r in rows if r["phase"]==phase]
        segments[phase]=dict(samples=len(g),first=g[0]["k"],last=g[-1]["k"],fromPos=g[0]["pos"],toPos=g[-1]["pos"],rawMatch=groups[phase]["rawMatch"],
             held=groups[phase]["held"],minY=min(r["h"] for r in g),maxY=max(r["h"] for r in g),minYaw=min(r["yaw"] for r in g),maxYaw=max(r["yaw"] for r in g))
    loss=[m for m in s["rawMismatches"] if m["phase"] in ("east","north")]
    episodes=[]
    for stall in s["stalls"]:
        ix=stall["record"]
        def neutral(r):return r["ok"] and not r["panel"] and not r["asked"] and not r["moved"] and all(abs(v-127)<=2 for v in r["axes"])
        start=ix
        while start>0 and neutral(rows[start-1]) and rows[start-1]["intended"]==rows[ix]["intended"]:start-=1
        end=ix+1
        while end<len(rows) and neutral(rows[end]) and rows[end]["intended"]==rows[ix]["intended"]:end+=1
        def window(r):
            w=r["window"];return dict(target=w["target"],targetIsFocus=w["focus"]==w["target"],targetIsForeground=w["foreground"]==w["target"],targetValid=w["targetValid"])
        first,last=rows[start],rows[end-1];prev=rows[max(0,start-1)];recovery=rows[end] if end<len(rows) else None
        episodes.append(dict(firstNeutral=first["k"],lastNeutral=last["k"],count=end-start,expected=first["intended"],afterGood=prev["k"],beforeAxes=prev["axes"],neutralAxes=first["axes"],
             deviceAndPanel=[first["ok"],first["panel"]],requested=first["asked"],admitted=first["moved"],samePosition=first["pos"]==last["pos"],
             previousFocus=window(prev),duringFocus=window(first),explicitEdge=stall["k"],firstRecovered=recovery["k"] if recovery else None,
             recoveredAxes=recovery["axes"] if recovery else None,recoveredDistance=recovery["moved"] if recovery else None))
    held=sum(r["held"] for r in groups.values());ok=sum(r["rawMatch"] for r in groups.values())
    save(RESULTS/"input-outcome15.json",dict(completed=s["complete"],completeHolds=held,matchingHolds=ok,stalls=s["stalls"],rawMismatches=s["rawMismatches"],
       enRouteMismatch=loss,episodes=episodes,otherAdmission=s["admission"],segments=segments,firstWithdrawnAttempt=load(RESULTS/"screening15/observations.json")["standalone"],
       titleMatched=all(r["window"]["targetValid"] for r in rows if r["window"]),focusOutcomes=s["focusStates"],
       hostDelivery="Window-directed Qt keyboard edges with the PCSX2 keyboard mapping. Any explicit repeat is recorded.",testing="PCSX2 nominal, ordinary DVD boot without HostFS or ELF override"))
if __name__=="__main__":
    for job in sys.argv[1:]:{"gs":gs,"input":input_result}[job]()
