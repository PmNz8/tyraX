"""Check actual qualified cuts, using a fresh stage-local independent ray cache."""
from lab16 import *
import qualify14 as oracle


ARMS={"terrainB","B15","bx15","oldView","compareB","C16","CX","proofC","proofCX","tripB",
      "returnB","tripC","returnC","shiftCheck","trialProof"}


def eligible():
    jobs=[]
    for arm in sorted(ARMS):
        for p in (RESULTS/arm).glob("*/summary.json"):
            name=p.parent.name
            if (not (p.parent/"host.json").exists() or not (p.parent/"H6.bin.gz").exists()
                or not (p.parent/"run.json").exists() or
                int(read_json(p.parent/"run.json")["config"].split()[-1])!=0):
                continue
            if (all((RESULTS/part/arm/(name+".json")).is_file() for part in ("timing14","stream13","quality13"))
                    and (RESULTS/"rays"/arm/(name+".json.gz")).is_file()):continue
            jobs.append((arm,name))
    return sorted(jobs,key=lambda p:(p[1].split("-")[0] not in baseline.CASES,p[1],p[0]))


if __name__=="__main__":
    oracle.eligible=eligible
    oracle.main("--watch" in sys.argv,int(os.environ.get("H16_WORKERS","3")))
    from rollup16 import plan
    import topology16
    topology16.verify(plan(("proof",)),partial=True)
