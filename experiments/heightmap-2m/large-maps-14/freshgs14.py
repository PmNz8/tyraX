"""Investigate the integrated DVD's visible GS wait at a matched pose and unchanged nominal profile."""
from lab14 import *
import replay14
import timing14
from package14 import copyfile
import subprocess


FIRST = "nw-40-fresh_10_1_3"
SECOND = "nw-40-fresh2_10_1_3"
HISTORICAL = "nw-40-q1_10_1_3"
OLD_ON_NEW = "nw-40-archived-disc-check_10_1_3"
NEW_ON_OLD = "nw-40-crossover_10_1_3"


def run():
    flight = load(replay14.FRESH / "results/optical-flight.json")
    assert flight["complete"]
    replay14.call("lab14.py", "live:" + SECOND)
    analyze()


def cross():
    assert load(replay14.FRESH/"results/optical-flight.json")["complete"]
    for name in ("H6.elf","build.json","map.json"):
        copyfile(WORK/"builds/A13"/name,replay14.FRESH/"builds/A13"/name)
    assert digest(replay14.FRESH/"builds/A13/H6.elf")==load(RESULTS/"pin14.json")["A13"]["elf"]
    replay14.call("lab14.py","A13:"+OLD_ON_NEW)
    archived=Path(os.environ["H2ISO"])
    assert digest(archived)==load(RESULTS/"pin14.json")["disc"]["sha256"]
    subprocess.run([sys.executable,"-B","-u","lab14.py","live:"+NEW_ON_OLD],
                   env=dict(replay14.env,H2ISO=str(archived)),cwd=replay14.ROOT/"large-maps-14",check=True)
    analyze()


def brief(r):
    fields = ("k", "x", "z", "eye", "yaw", "pitch", "h", "legs", "n", "kept", "tri", "terrainBags", "objectBags",
              "pressure", "start", "done", "resident", "busy", "missing", "inflight", "screen", "moved")
    return {k:r[k] for k in fields} | {k:r[k]/MS for k in ("align", "pack", "service", "interval", "io", "drain", "finish", "terrainRelease", "modelRelease")}


def analyze():
    fresh_results = replay14.FRESH / "results"
    arms = {"A13": RESULTS / "A13" / HISTORICAL, "B14": RESULTS / "B14" / HISTORICAL,
            "integratedComparisonDisc": RESULTS / "finalLive" / HISTORICAL,
            "releaseDisc1": fresh_results / "live" / FIRST, "releaseDisc2": fresh_results / "live" / SECOND}
    optional={"archivedControlOnReleaseDisc":fresh_results/"A13"/OLD_ON_NEW,"integratedOnArchivedDiscAgain":fresh_results/"live"/NEW_ON_OLD}
    arms.update({arm:path for arm,path in optional.items() if (path/"host.json").is_file()})
    records = {arm:read(path)[-1] for arm,path in arms.items()}
    horizons = {}
    for arm,rs in records.items():
        seen = [r for r in rs if not r["screen"] & 1]
        over=[r["k"] for r in seen if r["service"]/MS > GAME]
        horizons[arm] = dict(timing=timing14.stats(seen,"service",GAME),
                             peakAlign=brief(max(seen,key=lambda r:r["align"])),
                             overPeriod=over,overrunContexts=[[brief(r) for r in rs[max(0,k-1):k+2]] for k in over])
    events = []
    for arm in ("releaseDisc1", "releaseDisc2",*(arm for arm in optional if arm in records)):
        rs = records[arm]
        i = horizons[arm]["peakAlign"]["k"]
        peak = rs[i]
        peers = {}
        for peer,others in records.items():
            same = [r for r in others if r["legs"]==peak["legs"] and (r["screen"] & 1)==(peak["screen"] & 1) and
                    all(abs(r[k]-peak[k]) <= .0001 for k in ("x","z","eye","yaw","pitch","h"))]
            if not same:
                peers[peer] = None
                continue
            r = min(same,key=lambda r:abs(r["k"]-i))
            peers[peer] = dict(frame=brief(r),sameCut=np.array_equal(r["active"],peak["active"]),
                               samePlan=np.array_equal(r["plan"],peak["plan"]),sameTriangles=r["tri"]==peak["tri"])
        events.append(dict(source=arm,local=[brief(r) for r in rs[max(0,i-2):i+3]],atSameCamera=peers))
    playback={}
    for raw in (path for path in arms.values() if path.is_relative_to(fresh_results)):
        build,label=raw.parent.name,raw.name
        replay14.call("timing14.py",build+":"+label)
        reduced=fresh_results/"timing14"/build/(label+".json")
        copyfile(reduced,RESULTS/"reproduction"/label/"timing14.json")
        copyfile(fresh_results/"contexts14"/build/(label+".json.gz"),RESULTS/"reproduction"/label/"contexts14.json.gz")
        for p in raw.iterdir():
            if p.is_file():copyfile(p,RESULTS/"reproduction"/label/p.name)
        record=load(raw/"run.json")
        playback[label]={k:record[k] for k in ("elf","disc","profile","hostfs","config")}
    save(RESULTS/"freshGS14.json",dict(runs=horizons,events=events,receipts=playback))
    print("Fresh DVD synchronization",[(a,d["peakAlign"]["align"],d["timing"]["lost"]) for a,d in horizons.items()],flush=True)


if __name__=="__main__":
    {"run":run,"cross":cross,"analyze":analyze}[sys.argv[1]]()
