"""Replay the eight pack/route/budget combinations with immediate and delayed availability."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def summarize(rows):
    def total(key):
        return sum(int(r[key]) for r in rows)

    def maximum(key):
        return max(int(r[key]) for r in rows)

    counts = dict(frames=len(rows),publications=total("published"),retargets=total("retarget"),
                  streamAdmissionFailures=total("blocked_ram"),postPublicationOverBudget=total("postpublish_over"),
                  visibleBudgetDenials=total("visible_cost_denials"),streamBudgetDenials=total("logical_ram_denials"),
                  maxVisibleTriangles=maximum("visible_triangles"),peakStreamBytes=maximum("peak_stream_bytes"),
                  maxVisitedPublished=maximum("visited"),maxVisitedDesired=maximum("desired_visited"),
                  framesWithCoarserThanDesiredVisibleBags=sum(int(r["visible_underrefined"])>0 for r in rows))
    for action,name in (("1","splits"),("2","merges")):
        counts[name] = sum(r["choice"]==action and r["published"]=="1" for r in rows)
    counts["turns"] = {r["frame"]:r for r in rows if r["frame"] in ("1188","1980")}
    return counts


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("executable",type=Path)
    p.add_argument("windows",type=Path,help="frozen route-windows.csv.gz")
    p.add_argument("e32",type=Path)
    p.add_argument("e64",type=Path)
    p.add_argument("out",type=Path)
    args = p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    results = {}
    with tempfile.TemporaryDirectory() as work:
        route_file = Path(work)/"route-windows.csv"
        with gzip.open(args.windows,"rb") as src,route_file.open("wb") as dst:
            shutil.copyfileobj(src,dst)
        for model,pack in (("E32",args.e32),("E64",args.e64)):
            for route in (0,1):
                for cap in (10000,15000):
                    for delay in (0,3):
                        tag = f"{model}-r{route}-cap{cap}-delay{delay}"
                        path = Path(work)/"frames.csv"
                        subprocess.run([str(args.executable.resolve()),pack,route_file,str(route),
                                        str(cap),str(delay),path],check=True)
                        with path.open(newline="") as raw:
                            results[tag] = summarize(list(csv.DictReader(raw)))
                        with path.open("rb") as raw,(args.out/(tag+".csv.gz")).open("wb") as out:
                            with gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0) as compressed:
                                shutil.copyfileobj(raw,compressed)
        poses={(0,3016),(1,100),(1,1188),(1,1980)}
        with route_file.open(newline="") as src:
            reader=csv.reader(src);head=next(reader)
            held=[row for row in reader if (int(row[0]),int(row[1])) in poses]
        controls=Path(work)/"held.csv"
        with controls.open("w",newline="") as dst:
            writer=csv.writer(dst);writer.writerow(head)
            for idx,row in enumerate(held):
                for frame in range(500):
                    writer.writerow([row[0],idx*1000+frame,*row[2:]])
        stationary=[]
        for model,pack in (("E32",args.e32),("E64",args.e64)):
            for route in (0,1):
                path=Path(work)/"held-results.csv"
                subprocess.run([str(args.executable.resolve()),pack,controls,str(route),"15000","0",path],check=True)
                with path.open(newline="") as raw:
                    rows=list(csv.DictReader(raw))
                for idx,row in enumerate(held):
                    if int(row[0])!=route: continue
                    tail=[r for r in rows if idx*1000+400<=int(r["frame"])<idx*1000+500]
                    publications=sum(int(r["published"]) for r in tail)
                    assert len(tail)==100 and publications==0, (model,route,row[1],publications)
                    stationary.append(dict(model=model,route=route,pose=int(row[1]),settledFrames=100,
                                           publications=publications))
        (args.out/"stationary.json").write_text(json.dumps(stationary,indent=2)+"\n",encoding="utf-8")
    (args.out/"summary.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
