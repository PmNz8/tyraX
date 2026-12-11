"""Observe terrain rays independently of objects, panel and the guest arrival heuristic."""
from lab12 import *
import observe11 as previous
from concurrent.futures import ProcessPoolExecutor
oldmarks = previous.marks
def marks(name,m,rows):
    tag=name.split("_")[0].split("-")[0]
    if tag in ("slope","ridge","border"):
        reveal=next((r["i"] for r in rows if not r["screen"]&1),len(rows))
        return sorted({0,reveal}|{reveal+1+off for off in [0,56,100,155,168,250,266,325,405,475,550,605,695,735,790]
              if reveal+1+off+35 < len(rows)})
    if tag=="journey":
        return [r["i"] for k,r in enumerate(rows) if k and r["i"]>=0 and r["legs"]!=rows[k-1]["legs"]]+[0]
    if tag=="revisit":return [0,220,440,660,880]
    if tag=="keyboard":
        return [r["i"] for k,r in enumerate(rows) if k>0 and
                (r["clip"]!=rows[k-1]["clip"] or bool(r["screen"]&1)!=bool(rows[k-1]["screen"]&1))]+[0]
    return oldmarks(name,m,rows)
previous.observer.marks=marks

def run(job):
    arm,kind,name=job
    if kind=="placement":
        import placement11
        placement11.check((arm,name))
    elif kind=="entry":
        import entry11
        entry11.analyze(arm,name)
    elif kind.startswith("vs-"):
        previous.replay(arm,name,kind[3:])
    else:
        previous.observer.assess(arm,name,kind)
if __name__=="__main__":
    jobs=[]
    for group in sys.argv[1:]:
        arm,kind,*names=group.split(":")
        jobs.extend((arm,kind,name) for name in names)
    with ProcessPoolExecutor(min(int(os.environ.get("H12_WORKERS","3")),len(jobs))) as pool:
        list(pool.map(run,jobs))
