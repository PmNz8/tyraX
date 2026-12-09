"""Independent targets from actual camera words, and one uninterrupted episode ledger per boot."""
import argparse
import hashlib
import math
from pathlib import Path
import struct
import sys
from types import SimpleNamespace

import numpy as np
from read6 import DVD, MS, FIELD, decode, portable, read_csv, write_csv
from compose import HERE
sys.path.insert(0, str(HERE.parent / "terrain-dvd-stage5"))
from restart import coverage, deadlines3, Oracle, Package


def targets(work, rows):
    raw = b"".join(struct.pack("<6I", *(int(r[k]) for k in ("x", "y", "z", "atX", "atY", "atZ"))) for r in rows)
    path = work / ("targets-" + hashlib.sha256(raw).hexdigest()[:16] + ".csv.gz")
    if not path.exists():
        pack = work / "inputs/R16"
        oracle = Oracle(Package((pack / "QINDEX.BIN").read_bytes(), (pack / "QGEOM.BIN").read_bytes()))
        previous = None
        solved = []
        for f, pose in enumerate(np.frombuffer(raw, "<f4").astype(float).reshape(-1, 6)):
            eye = pose[:3]
            forward = pose[3:] - eye
            forward /= np.linalg.norm(forward)
            right = np.cross(forward, [0, 1, 0])
            right /= np.linalg.norm(right)
            up = np.cross(right, forward)
            s = math.tan(math.pi/6)
            planes = np.array([forward, -forward, right+forward*s*(512/448), -right+forward*s*(512/448),
                               up+forward*s, -up+forward*s])
            cam = SimpleNamespace(eye=eye, planes=planes, offset=np.array([-.1,51200,0,0,0,0])-planes@eye, focal=224/s)
            xz = eye[[0,2]]
            lead = np.zeros(2) if previous is None else np.clip((xz-previous)*60, -32, 32)
            previous = xz
            def tiles(x):
                return np.clip(((x + 512)/32).astype(int), 0, 31)
            keep = (*(-512+32*np.maximum(0, tiles(xz+np.minimum(lead, 0)-256)-2)),
                    *(-512+32*np.minimum(32, tiles(xz+np.maximum(lead, 0)+256)+3)))
            wanted = oracle.plan(cam, keep, 15000, "strip")[1]
            solved.append(dict(frame=f, visibleNodeAndMask=" ".join(f"{n}:{m}" for n, m in sorted(wanted.items()))))
        write_csv(path, solved)
    return path


def analyze(work, case):
    rows = read_csv(case / "decoded/timeline.csv.gz")
    target = targets(work, rows)
    from restart import load_targets
    wanted = load_targets(target)
    stream = case / "stream"
    out = case / "spatial"
    deadlines3.main(stream, target, out)
    n, events, mask = decode.read(stream)
    episodes = read_csv(out / "episodes.csv.gz")
    for e in episodes:
        b, end = int(e["birth"]), int(e["end"])
        e["observedMs"] = (int(rows[min(end,n-1)]["set"])-int(rows[b]["set"]))/MS
        e["poseDelayMs"] = e["submissionEndMs"] = ""
        e["inGameTime"] = False
        if e["first"]:
            row = rows[int(e["first"])]
            e["poseDelayMs"] = (int(row["set"])-int(rows[b]["set"]))/MS
            e["submissionEndMs"] = (int(row["ended"])-int(rows[b]["set"]))/MS
            e["inGameTime"] = e["submissionEndMs"] <= 30*FIELD/MS
    write_csv(out / "episodes.csv.gz", episodes)
    old = set()
    versions = {0:0}
    funding = None
    pubs, focus = [], []
    for f in range(n):
        before = coverage(old, versions, wanted[f])
        group = funding
        for j, (kind, a, b, _, d) in enumerate(events[f]):
            if kind == 60 and (j+1 == len(events[f]) or events[f][j+1][0] != 1):
                continue
            if kind in (4,10):
                versions[a] = d & 15
            if kind == 52:
                group = funding = (a,b,f)
            if kind == 53 and funding and a == funding[0]:
                funding = None
            if (kind in (1,2,3,4,5,6,11,52,53,60) and
                    (a in (33,34,142) or (kind in (1,4,6) and d>>4 in (33,34,142)) or
                     (kind in (52,53) and b in (33,34,142)))):
                focus.append([f,kind,a,b,d])
        cut = set(mask(f,2))
        value = int(rows[f]["q_cutHash"])
        if value:
            after = coverage(set(mask(f,3)), versions, wanted[f])
            pubs.append(dict(f=f, parent=(value & 0x7fffffff)-1, merge=bool(value>>31),
                             group=group, gain=sorted(after-before), linked=None))
        old = cut
    for i, p in enumerate(pubs):
        group = p["group"]
        if group and group[1] == p["parent"]:
            for q in pubs[i+1:]:
                if q["group"] != group:
                    break
                if q["parent"] == group[0] and q["gain"]:
                    p["linked"] = q["f"]
                    break
    def counts(values):
        served = [e for e in values if e["first"]]
        return dict(total=len(values), served=len(served), within30=sum(e["within30"] == "True" for e in values),
                    byGameTime=sum(e["inGameTime"] for e in values),
                    pending=sum(not e["first"] and int(e["end"]) == n for e in values),
                    expired=sum(not e["first"] and int(e["end"]) < n for e in values),
                    servedP95ms=float(np.percentile([e["submissionEndMs"] for e in served],95)) if served else None)
    held = [e for e in episodes if e["held30"] == "True"]
    overlap = [e for e in held if int(e["end"])>1128]
    already = [e for e in overlap if e["first"] and int(e["first"])<1128]
    first = lambda test: next((p["f"] for p in pubs if p["f"]>=1128 and test(p)), None)
    summary = dict(targetSHA256=portable.sha(target), held=counts(held), all=counts(episodes),
                   after1128=dict(previous=len(already), newOrPending=counts([e for e in overlap if e not in already]),
                                  firstPublication=first(lambda p: True), firstGain=first(lambda p:p["gain"]),
                                  firstLinkedDonor=first(lambda p:p["linked"] is not None)),
                   publications=pubs, focus=focus)
    portable.write(out / "progress.json", summary)
    print(case.parent.name, summary["held"], summary["after1128"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    work = p.parse_args().work.resolve()
    for path in sorted((work / "runs").glob("A*/legacy/decoded/timeline.csv.gz")):
        analyze(work, path.parents[1])
