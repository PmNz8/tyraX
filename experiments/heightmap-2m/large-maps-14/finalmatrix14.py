"""Qualify the isolated high-view repair and the integrated release on the same nominal disc."""
from lab14 import *
import matrix14

def repaired():
    # The initial four controls remain the recorded B14x and A13x results.
    for i,name in enumerate(("sideband","cornerband","interiorband","approach","turncut")):
        label=name+"-q1_10_1_3"
        if name=="interiorband":launch("interiorA",label)
        for arm in (("repairX","finalX") if i%2==0 else ("finalX","repairX")):launch(arm,label)

def integrated():
    hardest=load(RESULTS/"hardest14.json")
    cases=[hardest["side"]["label"],hardest["corner"]["label"],"nw-20-q1_10_1_3","border-q1_10_1_3","pad_10_1_3","speed40-q1_10_1_3"]
    # Also exercise any historical path on which height and pitch can enable the
    # changed allocation outside the old band. Include large pitch with hysteresis.
    affected=[]
    for path in sorted((RESULTS/"B14").glob("*/summary.json")):
        if path.parent.name in cases:continue
        _,_,rows=read(path.parent)
        if any(r["h"]>=72 and r["pitch"]>=43.9 and min(r["px"],r["pz"],32767-r["px"],32767-r["pz"])>1008 for r in rows):
            affected.append(path.parent.name)
    save(RESULTS/"affected14.json",dict(hard=cases,additional=affected))
    for label in dict.fromkeys(cases+affected):
        launch("B14",label);launch("finalLive",label)
    for name in ("nw-40","cornerband","interiorband"):launch("finalProof",name+"-w_10_1_3")
def memory():
    hardest=load(RESULTS/"hardest14.json")
    cases=("start","relocate","revisit","pressure",hardest["side"]["label"].split("-q")[0],
        hardest["corner"]["label"].split("-q")[0],"long40")
    for parts,left,right in ((3,"minimalA","finalPlay"),(0,"terrainMinA","finalBare")):
        for i,name in enumerate(cases):matrix14.pair(f"{name}-mem_10_1_{parts}",left,right,i%2)
def film():
    for arm in ("A13","B14","finalLive"):launch(arm,"nw-40-film_10_1_3_1006")
    launch("finalX","cornerband-film_10_1_3_1006")

def high_memory():
    for parts,left,right in ((3,"minHighA","minHighFinal"),(0,"bareHighA","bareHighFinal")):
        for i,name in enumerate(("cornerband","interiorband")):
            matrix14.pair(f"{name}-mem_10_1_{parts}",left,right,i%2)
if __name__=="__main__":
    for job in sys.argv[1:]:
        print("BEGIN",job,flush=True)
        if job in ("nw","edges","fresh","state","short","long","witness"):matrix14.run(job)
        else:{"repair":repaired,"integrated":integrated,"memory":memory,"film":film,
              "high-memory":high_memory,"profile":lambda:launch("profileB","nw-40-profile_10_1_0")}[job]()
        print("DONE",job,flush=True)
