"""Score observed cuts against the original independent FP32 ray oracle and emitted witnesses."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from functools import lru_cache
import hashlib
import json
import sqlite3
import struct
import time
from lab14 import *
import observe13
import stream13
from quality7 import q
import timing14

ARMS={"terrainA","terrainB","A13","A13x","B14","B14x","eastReturnA","eastReturnB",
      "live","liveX","liveProof","witnessA","witnessB","witnessX"}
original_score=observe13.score
db=None
pending=0
def scored(sim,r,n,diagnose):
    # This cache shares only independent ray observations. The resolver still checks
    # every distinct recorded cut and verifies each actual ordered XYZ witness.
    global db,pending
    if db is None:
        db=sqlite3.connect(WORK/"ray-cache.sqlite",timeout=120,isolation_level=None)
    pose=struct.pack("<10d5I",*(r[k] for k in ("x","z","eye","h","yaw","pitch","vx","vz","nx","nz")),
        r["cap"],r["tri"],r["pressure"],n,diagnose)
    key=hashlib.sha256(pose+r["active"].tobytes()+b"\xff"+r["plan"].tobytes()+
        np.asarray(sorted(sim.media.cache),dtype="<i4").tobytes()).digest()
    hit=db.execute("select data from rays where key=?",(key,)).fetchone()
    if hit:return json.loads(hit[0])
    result=original_score(sim,r,n,diagnose)
    db.execute("insert or ignore into rays values (?,?)",(key,json.dumps(result,separators=(",",":"))))
    return result

def one(job):
    arm,label=job
    observe13.score=scored
    try:
        observe13.run(arm,label)
        stream13.audit(arm,label)
        timing14.reduce(arm,label)
    except Exception as e:
        print("FAILED",arm,label,repr(e),flush=True);raise

def eligible():
    out=[]
    for arm in sorted(ARMS):
        for p in (RESULTS/arm).glob("*/summary.json"):
            folder=p.parent;l=folder.name
            if (l.endswith("_1006") or l=="disc" or not (folder/"host.json").exists() or not (folder/"H6.bin.gz").exists()
                or (RESULTS/"timing14"/arm/(l+".json")).exists() and (RESULTS/"stream13"/arm/(l+".json")).exists()):continue
            if "-pre_" in l or "-overhead_" in l:
                if arm!="A13" and arm!="A13x":continue
            out.append((arm,l))
    return out

def main(watch,workers):
    with sqlite3.connect(WORK/"ray-cache.sqlite") as db:
        db.execute("pragma journal_mode=WAL")
        db.execute("create table if not exists rays(key blob primary key,data text) without rowid")
    while True:
        work=eligible()
        if work:
            with ProcessPoolExecutor(min(workers,len(work))) as pool:
                tasks={pool.submit(one,job):job for job in work}
                for task in as_completed(tasks):task.result()
        if not watch or (WORK/"optics-done").exists() and not eligible():return
        time.sleep(8)
if __name__=="__main__":main("--watch" in sys.argv,int(os.environ.get("H14_WORKERS","2")))

