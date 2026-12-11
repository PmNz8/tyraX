"""Count every pre-reveal cycle and visible packet on the timed optical runs."""
from itertools import groupby
from lab13 import *
from reduce12 import PHASES

def collect(path):
    m,_,rows=read(path.parent)
    first=rows[0]["firstFlip"]/MS
    windows=[];elapsed=first;last_display=0.
    for covered,iterator in groupby(rows,lambda r:bool(r["screen"]&1)):
        group=list(iterator)
        if covered:
            panel_starts=[0]+[i for i,r in enumerate(group) if i and r["jump"]]+[len(group)]
            for a,b in zip(panel_starts,panel_starts[1:]):
                part=group[a:b]
                start_main=elapsed if not part[0]["k"] else last_display+part[0]["interval"]/MS
                elapsed=start_main+sum(r["interval"]/MS for r in part[1:])
                windows.append(dict(first=part[0]["k"],last=part[-1]["k"],updates=len(part),
                    firstPresentationMs=start_main,lastPresentationMs=elapsed,
                    totalMs={k:sum(r[k] for r in part)/MS for k in PHASES if k!="interval"},
                    peakServiceMs=max(r["service"] for r in part)/MS))
                last_display=elapsed
        else:
            elapsed=last_display+sum(r["interval"]/MS for r in group if r["k"])+ (first if not group[0]["k"] else 0.)
            last_display=elapsed
    visible=[r for r in rows[m["prepare"]:] if not r["screen"]&1]
    packet={}
    for key in ("packets","qwords","seq","terrainBags","objectBags","n","tri"):
        values=[r[key] for r in visible]
        packet[key]=dict(mean=sum(values)/len(values),maximum=max(values),total=sum(values)) if values else None
    return dict(firstPresentationMs=first,panel=windows,visibleSteps=len(visible),work=packet)

def main():
    report={}
    for arm in ("A12","A12r","B13","terrainTimeA","terrainTimeB"):
        for path in sorted((RESULTS/arm).glob("*/run.json")):
            if int(load(path)["config"].split()[-1]):continue
            report[arm+"/"+path.parent.name]=collect(path)
    save(RESULTS/"entry-costs13.json",report)
if __name__=="__main__":main()
