"""Run Stage 3's independent coverage verifier with the selected Stage 5 scheduler."""
import argparse
import csv
import inspect
import os
import gzip
import subprocess
from pathlib import Path
import shutil
import sys
from compose7 import edit, once, portable
import planning

S3=portable.EXPERIMENT/"stage3"
sys.path.insert(0,str(S3))
import host, scale

EXTRA="hits misses invalidations evictions steps queries atoms deferred abandoned continued reused".split()


def near_minimum(world,size):
    # Force just the tile below the stopped camera. Every coarser neighbour
    # violating 2:1 must split in every balanced refinement of this path.
    width=world//32
    x,z=width//2-4,width//2+3
    leaves={(0,0,width)}
    def split(t):
        a,b,n=t;h=n//2
        leaves.remove(t)
        leaves.update((i,j,h) for i in (a,a+h) for j in (b,b+h))
    def owner(i,j):
        return next(t for t in leaves if t[0]<=i<t[0]+t[2] and t[1]<=j<t[1]+t[2])
    while owner(x,z)[2]>size:split(owner(x,z))
    while True:
        extra=set()
        for a,b,n in leaves:
            for i,j in [(a-1,b),(a+n,b),(a,b-1),(a,b+n)]:
                if min(i,j)>=0 and max(i,j)<width:
                    t=owner(i,j)
                    if t[2]>2*n:extra.add(t)
        if not extra:return len(leaves)
        for t in extra:split(t)


def one(work,arm):
    path=work/"scale"/arm
    path.mkdir(parents=True,exist_ok=True)
    identity=portable.read(work/"runs"/"B-T2-light-1-1"/"identity.json")
    src=work/"stage5-overlays"/("S5-extended-"+identity["baseOverlay"][:16])
    overlay=path/"overlay"
    shutil.copytree(src,overlay,dirs_exist_ok=True)
    if "P" in arm:
        planning.apply(overlay,host=True)
        mask=sum(1<<(int(x)-1) for x in arm.split("P")[1])
        edit(overlay,"qcut.hpp",("inline unsigned policy7=0;",f"inline unsigned policy7={mask};"))
    args=argparse.Namespace(out=path,host=path,cxx=Path(os.environ["CXX"]),overlay=overlay)
    # Only the existing host store adapter. No checkpoint or earlier campaign is needed.
    frag=inspect.getsource(host.run).split("    snaps=")[0]
    adapter=dict(host.__dict__)
    exec(frag,adapter)
    adapter["run"](args)
    fixture=path/"adapter";fixture.mkdir(exist_ok=True)
    shutil.copyfile(S3/"host_fixture.cpp",fixture/"host_fixture.cpp")
    store=(S3/"scale_store.hpp").read_text()
    lo=store.index("    bool rough=");hi=store.index("    n.error",lo)
    # Constant physical patch including the 512 m equal-radius comparisons.
    store=store[:lo]+store[lo:hi].replace("worldMetres","1024")+store[hi:]
    store=once(store,"inline unsigned tableHigh","inline unsigned children=0;\ninline unsigned tableHigh")
    (fixture/"scale_store.hpp").write_text(store)
    src=(S3/"scale_fixture.cpp").read_text()
    src=once(src,"scale::metaReads=scale::metaMiss","planner_counts::frame={};scale::children=0;scale::metaReads=scale::metaMiss")
    src=once(src,"auto reads=scale::metaReads","auto child=scale::children;auto pc=planner_counts::frame;auto reads=scale::metaReads")
    src=once(src,"served,invalidated\\n","served,invalidated,children,"+",".join(EXTRA)+"\\n")
    src=once(src,"<<invalidatedCount<<'\\n';","<<invalidatedCount<<','<<child"+"".join("<<','<<pc."+k for k in EXTRA)+"<<'\\n';")
    src=once(src,"f<1280","f<(std::getenv(\"S7_LONG_HOLD\")?3200u:1280u)")
    src=once(src,"if(f>=1120)","if(f>=1120 && !std::getenv(\"S7_LONG_HOLD\"))")
    src=once(src,"<<sizeof(job)<<","<<sizeof(job)+sizeof(journal)+sizeof(proofCache)+sizeof(visibleCache)+sizeof(baselineMemory)<<")
    (fixture/"scale_fixture.cpp").write_text(src)
    scale.HERE=fixture
    d=scale.adapters(args)
    for name in ("planner_counts.hpp","proof.inc"):
        shutil.copyfile(overlay/name,d/name)
    edit(d,"proof.inc",("layout.owners[z * layout.width + x]","layout.ownerAt(x,z)"))
    edit(d,"admission.inc",("shape.owners[z*shape.width+x]","shape.ownerAt(x,z)"))
    edit(d,"qcut.hpp",("bool hasChildren(uint32_t n) const { return","bool hasChildren(uint32_t n) const { ++scale::children;return"))
    run=inspect.getsource(scale.main).replace("d=adapters(a)","d=a.out/'include'").replace("(1024,512),","(1024,512),(4096,512),(8192,512),")
    ns=dict(scale.__dict__)
    exec(run,ns)
    ns["main"](args)
    result=portable.read(path/"scaling.json")
    for x in result:
        assert "error" not in x,x
        rows=list(csv.DictReader((path/(x["case"]+".csv")).open()))
        for k in ["children",*EXTRA]:
            x["max"][k]=max(int(r[k]) for r in rows)
        x["bytes"]["jobProofAndJournal"]=x["bytes"].pop("group")
        x["nearLeafLowerBound"]={str(n*32):near_minimum(x["world"],n) for n in (1,2,4)}
        x["totals"]={k:sum(int(r[k]) for r in rows) for k in ("visits","metaReads","metaMiss","hashProbes","neighborTests","children",*EXTRA)}
        x["lod0Frames"]=sum(int(r["lod0"])>0 for r in rows)
        x["firstLod0"]=next((int(r["frame"]) for r in rows if int(r["lod0"])),None)
        x["holdLod0"]=int(rows[1119]["lod0"])
        x["holdPending"]=int(rows[1119]["queue"])
        x["holdSizeByDistance"]=[list(map(float,l.split()[4:])) for l in Path(str(path/(x["case"]+".csv"))+".cut").read_text().splitlines()]
    portable.write(path/"scaling.json",result)
    env=dict(os.environ,S7_LONG_HOLD="1");env["PATH"]=str(args.cxx.parent)+os.pathsep+env["PATH"]
    holds=[]
    for delay in (0,6):
        file=path/f"long-hold-{delay}.csv"
        subprocess.run([str(path/"scale.exe"),"1024","512","500",str(delay),str(file)],env=env,check=True)
        rows=list(csv.DictReader(file.open()))
        assert len(rows)==3200
        with gzip.open(str(file)+".gz","wb") as stream:stream.write(file.read_bytes())
        late=rows[1600:]
        holds.append(dict(delay=delay,lateStates=len({r["signature"] for r in late}),
                          latePublications=sum(int(r["publication"]) for r in late),lastChange=max(int(r["frame"]) for r in rows if int(r["publication"]))))
    portable.write(path/"holds.json",holds)


if __name__=="__main__":
    for arm in sys.argv[2:]:one(Path(sys.argv[1]).resolve(),arm)
