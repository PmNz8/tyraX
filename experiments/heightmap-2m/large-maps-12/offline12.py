"""Run the geometric, placement and timing reductions after the last PCSX2 exits."""
from lab12 import *
from concurrent.futures import ProcessPoolExecutor,as_completed
from observe12 import run as observe
from entry12 import evaluate
from actors12 import inspect
from motion12 import test as motion

HIST=["start_10_1_3","blind_10_1_3","flight_10_0_0","diagonal_10_0_0","reserve_10_0_0","pivot_10_0_0",
      "pivot_10_1_3","mix_10_1_3","pad_10_1_3","pressure_10_1_3","fault_10_1_3","relocate_10_1_3",
      "speed20-1_10_1_3","speed40-1_10_1_3"]
NEW=[s+"-q_10_1_3" for s in ("slope","ridge","border")]
def execute(task):
    which,*args=task
    if which=="observe":observe(args)
    elif which=="entry":evaluate(*args)
    elif which=="camera":inspect(*args)
    elif which=="motion":motion(*args)

def jobs(group):
    if group=="geometry":
        for arm in ["A","B"]:
            for name in HIST:yield ("observe",arm,"dense",name)
            for r in [1,2]:
                for speed in [20,40]:yield ("observe",arm,"route",f"long{speed}-{r}_10_1_3")
        for arm in ["sourceA","B"]:
            for name in NEW:yield ("observe",arm,"dense",name)
        yield ("observe","B","dense","revisit_10_1_3")
        yield ("observe","B","dense","keyboard-mapped_10_1_3")
        for arm in ["proof","witness11"]:
            for p in (RESULTS/arm).glob("*/summary.json"):yield ("observe",arm,"sites",p.parent.name)
        for arm in ["probeA","probeB"]:
            for name in ["long20-probe_10_1_3","journey_10_1_3"]:yield ("observe",arm,"route",name)
    if group=="surfaces":
        for arm in ["A","B"]:
            yield ("motion",arm,"reserve_10_0_0")
        for name in NEW:yield ("motion","B",name)
        for name in ["start_10_1_3","blind_10_1_3","relocate_10_1_3"]:
            yield ("observe","B","vs-A",name)
        for name in NEW:yield ("observe","B","vs-sourceA",name)
    if group=="actors":
        for arm in ["sourceA","B"]:
            for name in NEW:yield ("camera",arm,name)
        for arm in ["A","B"]:
            for name in ["blind_10_1_3","pad_10_1_3","speed40-1_10_1_3","long40-1_10_1_3"]:yield ("camera",arm,name)
        for arm,name in [("B","revisit_10_1_3"),("B","keyboard-mapped_10_1_3"),("proof","pressure_10_1_3"),
                         ("proof","border_10_1_3"),("probeB","journey_10_1_3")]:
            yield ("camera",arm,name)
    if group=="entries":
        for arm in ["A","B"]:
            for name in ["start_10_1_3","blind_10_1_3","relocate_10_1_3"]:yield ("entry",arm,name)
        for arm in ["sourceA","B"]:
            for name in NEW:yield ("entry",arm,name)
        yield ("entry","B","revisit_10_1_3")
        yield ("entry","B","keyboard-mapped_10_1_3")

if __name__=="__main__":
    errors={}
    for group in sys.argv[1:]:
        work=list(jobs(group))
        with ProcessPoolExecutor(min(int(os.environ.get("H12_WORKERS","5")),len(work))) as pool:
            futures={pool.submit(execute,t):t for t in work}
            for f in as_completed(futures):
                try:f.result()
                except Exception as e:
                    import traceback
                    job=":".join(futures[f]);errors[job]=traceback.format_exc()
                    print("FAILED",job,repr(e),flush=True)
        save(WORK/f"offline-{group}-errors.json",errors)
    if errors:raise SystemExit(1)
