"""Check real boot times, hashes and limits across all completed optical evidence."""
import json
from lab15 import *

def schedule():
    events=[];broken=[]
    for p in (WORK/"runs").glob("*/*/run.json"):
        arm,l=p.parent.parts[-2:]
        copy=RESULTS/arm/l
        if not (copy/"host.json").exists():broken.append(str(p.relative_to(WORK)));continue
        host=load(copy/"host.json");receipt=load(copy/"run.json")
        events.append(dict(id=arm+"/"+l,start=host["start"],finish=host["finish"],elf=receipt["elf"],iso=receipt["disc"],profile=receipt["profile"],hostfs=receipt["hostfs"]))
    fresh=WORK/"fresh-run/results/minB/disc"
    if (fresh/"host.json").exists():
        h=load(fresh/"host.json");r=load(fresh/"run.json")
        events.append(dict(id="rebuilt/boot",start=h["start"],finish=h["finish"],elf=r["elf"],iso=r["disc"],profile=r["profile"],hostfs=r["hostfs"]))
    c=load(RESULTS/"controller15.json")
    events.append(dict(id="standalone/flight",start=c["start"],finish=c["finish"],elf=c["elf"],iso=c["disc"],profile=c["profile"],hostfs=False))
    events.sort(key=lambda e:e["start"])
    overlaps=[(a["id"],b["id"],a["finish"]-b["start"]) for a,b in zip(events,events[1:]) if a["finish"]>b["start"]]
    screening=load(RESULTS/"screening15/observations.json")
    old=[dict(id="screening/"+r["arm"]+"/"+r["label"],start=r["start"],finish=r["finish"]) for r in screening["runs"]]
    h=load(OUT/"praca/fresh-run/results/minB/disc/host.json")
    old.append(dict(id="screening/boot",start=h["start"],finish=h["finish"]))
    r=screening["standalone"];old.append(dict(id="screening/flight-driver-stopped",start=r["start"],finish=r["finish"]))
    interrupted=[]
    for p in (RESULTS/"interrupted15").glob("*/host.json"):
        host=load(p)
        interrupted.append(dict(id="interrupted/"+p.parent.name,start=host["start"],finish=host["finish"],reason=load(p.parent/"reason.json")))
    incompleteTrace=[]
    for p in (RESULTS/"interrupted-trace15").glob("*/host.json"):
        host=load(p)
        incompleteTrace.append(dict(id="incomplete-trace/"+p.parent.name,start=host["start"],finish=host["finish"],reason=load(p.parent/"reason.json")))
    both=sorted(old+events+interrupted+incompleteTrace,key=lambda r:r["start"])
    combined=[(a["id"],b["id"]) for a,b in zip(both,both[1:]) if a["finish"]>b["start"]]
    save(RESULTS/"schedule15.json",dict(completed=len(events),incomplete=broken,overlaps=overlaps,runs=events,
         screeningWithTimes=len(old),interruptedBeforeQualification=interrupted,incompleteGuestTraces=incompleteTrace,
         withoutFullHostReceipt=screening["uncollected"],acrossBothWithKnownTimes=combined))
    assert not overlaps and not combined and {e["profile"] for e in events}=={load(RESULTS/"pin15.json")["profile"]}
if __name__=="__main__":schedule()
