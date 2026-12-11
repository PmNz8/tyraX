"""Run independent reductions after the last timed PCSX2 process exits."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from lab13 import *
import audit13
import observe13
import stream13
from quality7 import q
from functools import lru_cache

def jobs(which):
    final={"A12","A12r","B13","proof","terrainTimeA","terrainTimeB"}
    for path in sorted(RESULTS.glob("*/*/run.json")):
        arm,label=path.parent.parts[-2:]
        if arm not in final or label=="disc":continue
        info=load(path)
        fields=list(map(int,info["config"].split()))
        route=fields[0]
        if fields[-1]:continue
        if which=="geometry":
            # Historical repeats have per-frame timing. Compare all dense short
            # flights, and every stored long-return cut in both repetitions.
            if arm!="A12r" or "-q" in label:
                yield "rays",arm,label
        if which=="scene" and arm=="B13" and fields[7]==3:
            if route>=30 and "-q1_" in label or label.startswith(("border-qf","blind-qf","speed40-q1","revisit","slope-qf","ridge-qf","pad_")):
                yield "camera",arm,label
        if which=="movement" and arm=="B13" and label.startswith(("border-qf","speed40-q1")):
            yield "motion",arm,label
        if which=="stream" and (route>=30 or route in (17,18,21,26,28,3)):
            yield "stream",arm,label
    if which=="movement":
        hardest=load(RESULTS/"hardest.json")
        for key in ("side","corner"):
            name=hardest[key]["label"]
            yield "motion","B13",name

def execute(job):
    which,arm,label=job
    if which=="rays":observe13.run(arm,label)
    elif which=="stream":stream13.audit(arm,label)
    elif which=="camera":
        import actors12
        actors12.inspect(arm,label)
    elif which=="motion":
        import motion12
        motion12.test(arm,label)

def hardest():
    metrics={"side":[],"corner":[]}
    for i,site in enumerate(sites[:8]):
        name=site["name"];label=f"{name}-{site['speed']}-q1_10_1_3"
        m,t,rows=read(RESULTS/"B13"/label)
        g=[r for r in rows if not r["screen"]&1]
        timing=np.asarray([r["service"]/MS for r in g])
        # Choose persistent load rather than one asynchronous FINISH wait.
        key="side" if i<4 else "corner"
        metrics[key].append(dict(name=name,label=label,mean=timing.mean().item(),
            p95=float(np.percentile(timing,95)),p99=float(np.percentile(timing,99)),peak=float(timing.max())))
    selection={k:max(v,key=lambda row:(row["p95"],row["mean"])) for k,v in metrics.items()}
    selection["terrain"]=max((selection["side"],selection["corner"]),key=lambda r:(r["p95"],r["mean"]))
    selection["metrics"]=metrics
    save(RESULTS/"hardest.json",selection)
    print("Selected",selection["side"]["name"],selection["corner"]["name"],"terrain",selection["terrain"]["name"],flush=True)

if __name__=="__main__":
    for group in sys.argv[1:]:
        if group=="hardest":hardest();continue
        work=list(jobs(group))
        names={site["name"] for site in sites[:8]}
        work.sort(key=lambda job:(job[1]!="B13",job[2].split("-")[0] not in names,job[2]))
        with ProcessPoolExecutor(min(int(os.environ.get("H13_WORKERS","5")),len(work))) as pool:
            running={pool.submit(execute,job):job for job in work};failed=[]
            for task in as_completed(running):
                try:task.result()
                except Exception as error:
                    failed.append((running[task],repr(error)))
                    print("FAILED",failed[-1],flush=True)
            if failed:raise RuntimeError(failed)
