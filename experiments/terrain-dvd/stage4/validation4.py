"""Audit the bounded hold, extended motion, injected disc failures, and the ordinary disc."""
import argparse
import csv
import gzip
import hashlib
import json
import shutil
import sys
from pathlib import Path


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_rows(path):
    with gzip.open(path, "rt") as file:
        return list(csv.DictReader(file))


def extend(source, dest):
    shutil.copytree(source, dest)
    header = dest / "qdvd_stats.hpp"
    code = header.read_text()
    old = "capacity==2040 && frame>=1920"
    assert code.count(old) == 1
    header.write_text(code.replace(old, "(capacity==2040 || capacity==2400) && frame>=1920"),
                      encoding="utf-8", newline="\n")


def terminal(study, run, out):
    sys.path[:0] = [str(study / "stage4"), str(study / "stage3")]
    import metrics
    receipt = json.loads((run / "guest/run.json").read_text())
    rows = read_rows(run / "guest/frames.csv.gz")
    data = metrics.light(run / "guest/payload.bin")
    assert receipt["passed"] and len(rows) == len(data) == 2040
    assert (run / "QTEST.CFG").read_text().split()[7:10] == ["0", "0", "40"]
    assert (run / "STAGE2.CFG").read_text().split()[5:7] == ["2040", "0"]
    def section(begin, end):
        arr = data[begin:end]
        subset = rows[begin:end]
        cs = ("q_realReads", "q_readBytes", "q_geometryDone", "q_splits", "q_merges", "q_cancels", "q_usedBytes")
        sums = {field:int(arr[:,i].sum()) for i,field in enumerate(metrics.FIELDS)
                if field not in ("service", "maxOperation")}
        counts = {key:sum(int(r[key]) for r in subset) for key in cs}
        return dict(firstFrame=begin, lastFrame=end-1, plannerCounters=sums, streamCounters=counts,
                    queuePeak=max(int(r["q_queue"]) for r in subset),
                    visited=sum(int(r["q_visited"]) for r in subset),
                    desiredRange=[min(int(r["q_desired"]) for r in subset),max(int(r["q_desired"]) for r in subset)],
                    cutHashCount=len(set(r["q_cutHash"] for r in subset)))
    save(out,dict(lightElf=receipt["embedded_elf"]["sha256"], iso=receipt["image_sha256"],
                  rawPayloadSHA256=sha(run / "guest/payload.bin"), frames=len(rows),
                  last120=section(1800,1920), restart120=section(1920,2040)))


def rich_progress(study, run, index, out):
    sys.path.insert(0,str(study / "stage3"))
    from decode import read
    n, events, mask = read(run)
    rows = read_rows(run / "guest/frames.csv.gz")
    assert len(rows)==n and n in (2040,2400)
    def section(begin,end):
        grouped={}
        for f in range(begin,end):
            for k, node, gen, birth, detail in events[f]:
                grouped[k]=grouped.get(k,0)+1
        deposits=[f for f in range(begin,end) if int(rows[f]["q_splits"])+int(rows[f]["q_merges"])]
        read_completions=[f for f in range(begin,end) if any(ev[0]==9 and ev[-1] for ev in events[f])]
        return dict(frames=[begin,end-1], publicationFrames=deposits, pageCompleteFrames=read_completions,
                    completedGeometry=sum(int(r["q_geometryDone"]) for r in rows[begin:end]),
                    visited=sum(int(r["q_visited"]) for r in rows[begin:end]),
                    needsAtEndpoints=[len(mask(begin,0)),len(mask(end-1,0))],
                    visibleNodeSetCount=len({tuple(mask(f,3)) for f in range(begin,end)}),
                    activeLeasesPeak=max(int(r["q_queue"]) for r in rows[begin:end]),events=grouped)
    r=json.loads((run / "guest/run.json").read_text())
    detail=dict(frames=n,elf=r["embedded_elf"]["sha256"],iso=r["image_sha256"],
                rawPayloadSHA256=sha(run/"guest/payload.bin"),terminal=section(1800,1920),
                firstRestart=section(1920,2040))
    if n==2400:detail["extendedRestart"]=section(2040,2400)
    save(out,detail)


def fault(study, run, out):
    sys.path.insert(0,str(study / "stage3"))
    from decode import read
    n,events,mask=read(run)
    receipt=json.loads((run/"guest/run.json").read_text())
    assert receipt["passed"]
    cfg=[int(s) for s in (run/"QTEST.CFG").read_text().split()]
    proof=json.loads((run/"derived/stream.json").read_text())
    rows=read_rows(run / "guest/frames.csv.gz")
    starts={};ends={};linked={};active=set();bad={};ready={};pub={};initial={}
    requests={};samples=[]
    for f in range(n):
        for kind,node,gen,birth,detail in events[f]:
            key=(node,gen)
            if kind==1:
                active.add(key);requests.setdefault(key,[]).append(f)
            elif kind in (4,6):
                if kind==4:
                    assert key in active
                    pub.setdefault(key,[]).append(f)
                active.discard(key)
            elif kind==7:
                bad.setdefault(key,[]).append(f)
            elif kind==3:
                ready.setdefault(key,[]).append(f)
            elif kind==10:
                initial[key]=f
            elif kind==8:
                assert node not in starts
                starts[node]=(f,birth,detail)
            elif kind==9:
                assert node in starts and node not in ends
                start,lba,sectors=starts[node]
                assert birth==lba and detail in (0,sectors) and f-start>=cfg[5]
                ends[node]=(f,detail)
            elif kind==11:
                assert key in active and detail in starts
                assert starts[detail][0]==f
                linked[detail]=key
        if bad:
            for key,failures in bad.items():
                if any(t<=f for t in failures) and key not in initial:
                    # An earlier or other generation of this node may still be drawn.
                    for publish in pub.get(key,[]):
                        earlier=[t for t in failures if t<=publish]
                        if earlier:assert any(max(earlier)<=at<=publish for at in ready.get(key,[]))
    failed=[seq for seq,(f,sectors) in ends.items() if not sectors]
    recovered=[seq for seq in failed if any(new>seq and starts[new][1]==starts[seq][1] and detail for new,(f,detail) in ends.items())]
    assert set(starts)==set(linked)
    mb=receipt["mailbox_words"]
    assert failed and len(bad)==mb[8] and proof["allCover"] and proof["balanced"] and proof["allSubmittedCostsMatch"]
    for seq in failed:
        samples.append(dict(sequence=seq,start=starts[seq][0],error=ends[seq][0],
                            lba=starts[seq][1],leasedVariant=list(linked[seq]),
                            nextSuccess=next((dict(sequence=new,frame=f) for new,(f,sectors) in ends.items()
                                              if new>seq and starts[new][1]==starts[seq][1] and sectors),None)))
    er=[]
    for key,failures in bad.items():
        er.append(dict(node=key[0],generation=key[1],failed=failures,ready=ready.get(key,[]),
                       published=pub.get(key,[])))
    save(out,dict(frames=n,elf=receipt["embedded_elf"]["sha256"],iso=receipt["image_sha256"],
         payloadSHA256=sha(run/"guest/payload.bin"),inject=dict(delayFrames=cfg[5],failEvery=cfg[6],crcNode=cfg[10]),
         observedReadStarts=len(starts),readErrors=len(failed),samePageRecoveries=len(recovered),
         everyReadStartLinkedToLiveNodeGeneration=True,completeReadsWithCorrectLbaAndDelay=len(ends),
         lastOutstandingSequences=sorted(set(starts)-set(ends)),crcCases=er,crcCount=mb[8],
         retries=mb[21] if len(mb)>21 else None,submissions=mb[9],
         publications=sum(int(r["q_splits"])+int(r["q_merges"]) for r in rows),
         actualOpticalErrors=samples,canonicalCutsChecked=proof["verifiedCuts"],balanced=proof["balanced"],
         allCover=proof["allCover"],submittedRecordsTrianglesAndPacketsMatch=proof["allSubmittedCostsMatch"]))


def game(run, out):
    receipt = json.loads((run / "guest/run.json").read_text())
    iso=run/"Skalna-Dolina-etap3.iso"; elf=run/"build/bin/t2m.elf"
    layout=json.loads(iso.with_suffix(".layout.json").read_text())
    assert receipt["passed"] and receipt["image_sha256"]==layout["sha256"]==sha(iso)==sha(run/"independent.iso")
    assert receipt["embedded_elf"]["sha256"]==sha(elf)
    flight=json.loads((run/"guest/controls/flight.json").read_text())
    assert flight["passed"] and flight["readCount"] and flight["submits"] and flight["CRC"]==0
    out.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(iso,out/"Skalna-Dolina-etap4.iso")
    shutil.copyfile(elf,out/"Skalna-Dolina-etap4.elf")
    shutil.copyfile(iso.with_suffix(".layout.json"),out/"layout.json")
    shutil.copyfile(run/"guest/controls/flight.json",out/"flight.json")
    shutil.copyfile(run/"guest/iop-modules.json",out/"iop-modules.json")
    shutil.copyfile(run/"QTEST.CFG",out/"QTEST.CFG")
    clean_keys=("passed","image_sha256","embedded_boot_name","embedded_elf","pcsx2_sha256","hostfs","physical_drive","execution_marker","reads")
    clean={k:receipt[k] for k in clean_keys}
    clean["independentlyAuthoredDiscSHA256"]=sha(run/"independent.iso")
    clean["settingsSha256"] = sha(run / "guest/settings.ini")
    clean["pineEntry"] = receipt["pine_entry"]
    clean["copiedElfSHA256"]=sha(out/"Skalna-Dolina-etap4.elf")
    clean["copiedDiscSHA256"]=sha(out/"Skalna-Dolina-etap4.iso")
    save(out/"verification.json",clean)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sp=p.add_subparsers(dest="action",required=True)
    for name,args in [("extend","source dest"),("terminal","study run out"),("progress","study run index out"),("fault","study run out"),("game","run out")]:
        child=sp.add_parser(name)
        for arg in args.split():child.add_argument(arg,type=Path)
    a=vars(p.parse_args())
    {"extend":extend,"terminal":terminal,"progress":rich_progress,"fault":fault,"game":game}[a.pop("action")](**a)
