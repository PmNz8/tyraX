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
      "live","liveX","liveProof","witnessA","witnessB","witnessX","finalLive","finalX","finalProof","repairX","interiorA"}
original_score=observe13.score
original_rebuild=q.rebuild
db=None
activity={}
def connection():
    global db
    if db is None:
        db=sqlite3.connect(WORK/"ray-cache.sqlite",timeout=120,isolation_level=None)
        db.execute("pragma synchronous=NORMAL")
        db.execute("create table if not exists verified(key blob primary key,error real) without rowid")
    return db
def geometry_key(r,pages):
    pose=struct.pack("<12d6I",*(r[k] for k in ("x","z","eye","h","yaw","pitch","vx","vz","nx","nz","visible","nextVisible")),
        r["cap"],r["tri"],r["pressure"],r["kept"],r["n"],r["count"])
    return hashlib.sha256(pose+r["active"].tobytes()+r["plan"].tobytes()+np.asarray(sorted(pages),dtype="<i4").tobytes()).digest()
def count(key):activity[key]=activity.get(key,0)+1
def rebuilt(sim,r,actual):
    key=geometry_key(r,sim.media.cache)
    if actual is None:
        hit=connection().execute("select error from verified where key=?",(key,)).fetchone()
        if hit:
            count("identicalVerifiedCut");return dict(contactError=hit[0])
    rec=original_rebuild(sim,r,actual)
    sim.loadedKey=key
    connection().execute("insert or ignore into verified values (?,?)",(key,rec["contactError"]))
    count("freshWitness" if actual is not None else "freshCut")
    return rec
def scored(sim,r,n,diagnose):
    key=geometry_key(r,sim.media.cache)
    raykey=key+struct.pack("<II",n,diagnose)
    hit=connection().execute("select data from rays where key=?",(raykey,)).fetchone()
    if hit:
        count("identicalRayInput");return json.loads(hit[0])
    if getattr(sim,"loadedKey",None)!=key:
        original_rebuild(sim,r,None);sim.loadedKey=key
    result=original_score(sim,r,n,diagnose)
    connection().execute("insert or ignore into rays values (?,?)",(raykey,json.dumps(result,separators=(",",":"))))
    count("freshRayGrid")
    return result

def one(job):
    arm,label=job
    activity.clear()
    observe13.score=scored
    q.rebuild=rebuilt
    try:
        observe13.run(arm,label)
        stream13.audit(arm,label)
        timing14.reduce(arm,label)
        if activity:save(RESULTS/"observer-reuse14"/arm/(label+".json"),dict(activity))
    except Exception as e:
        print("FAILED",arm,label,repr(e),flush=True);raise

def eligible():
    out=[]
    selected=os.environ.get("H14_OBSERVE_ARMS")
    for arm in sorted(set(selected.split(",")) if selected else ARMS):
        for p in (RESULTS/arm).glob("*/summary.json"):
            folder=p.parent;l=folder.name
            if ("-film_" in l or l=="disc" or not (folder/"host.json").exists() or not (folder/"H6.bin.gz").exists()
                or all((RESULTS/part/arm/(l+".json")).exists() for part in ("timing14","stream13","quality13"))
                and (RESULTS/"rays"/arm/(l+".json.gz")).exists()):continue
            if "-pre_" in l or "-overhead_" in l:
                if arm!="A13" and arm!="A13x":continue
            out.append((arm,l))
    return sorted(out,key=lambda item:(item[1].split("-")[0] not in CASES,
        item[0] not in ("witnessB","liveProof","B14","terrainB","live"),item[1],item[0]))

def main(watch,workers):
    with sqlite3.connect(WORK/"ray-cache.sqlite") as db:
        db.execute("pragma journal_mode=WAL")
        db.execute("create table if not exists rays(key blob primary key,data text) without rowid")
    while True:
        work=eligible()[:2*workers]
        if work:
            with ProcessPoolExecutor(min(workers,len(work))) as pool:
                tasks={pool.submit(one,job):job for job in work}
                for task in as_completed(tasks):task.result()
        if not eligible():
            if not watch or (WORK/"optics-done").exists():return
            time.sleep(8)
if __name__=="__main__":main("--watch" in sys.argv,int(os.environ.get("H14_WORKERS","2")))
