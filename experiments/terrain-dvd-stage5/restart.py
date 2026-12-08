"""Extend the independent paced-40 spatial targets and audit actual deliveries from boot."""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

DVD = Path(__file__).resolve().parents[1] / "terrain-dvd"
sys.path[:0] = [str(DVD / name) for name in ("stage3", "stage2study", "regular", "stage2runtime")]
import deadlines3
from cut_oracle import Oracle
from validate import Package


def load_targets(path):
    with gzip.open(path, "rt") as source:
        rows = list(csv.reader(source))[1:]
    if any(int(row[0]) != i for i, row in enumerate(rows)):
        raise ValueError(f"Discontinuous targets: {path}")
    return [{int(i): int(m) for i, m in (entry.split(":") for entry in row[1].split())} for row in rows]


def targets(work):
    from deadlines import pose_at

    kit = work / "inputs/kit"
    terrain = work / "inputs/R16"
    heights = np.fromfile(kit / "reference_native/game/measured/t2m.elf", offset=3472824,
                          count=513**2, dtype="<f4").reshape(513, 513)
    if hashlib.sha256(heights.tobytes()).hexdigest() != "a9be79abf6fcb7caeb2aa654824abc349b80de1e55d2587ba7a6a6a2865a1975":
        raise ValueError("Unexpected native collision heights")
    oracle = Oracle(Package((terrain / "QINDEX.BIN").read_bytes(), (terrain / "QGEOM.BIN").read_bytes()))
    frozen = load_targets(work / "inputs/stage3/deadlines/targets-40.csv.gz")
    assert len(frozen) == 1500 and all(row == frozen[-1] for row in frozen[1322:])
    hold = pose_at(1320, heights, 40)

    def pose(f):
        if f < 1920:
            return pose_at(max(0, f), heights, 40)
        # All 480 added frames are on the return leg at z=-96 m and 52 m AGL.
        # This z is exactly native sample row 208. The frozen look direction,
        # projection and six plane normals remain constant through the restart.
        advance = 1201 + f - 1920
        x = -320.0 + 1280.0 - advance * 40.0 / 60.0
        ix = (x + 512.0) / 2.0
        h0, h1 = heights[208, int(ix):int(ix)+2]
        eye = np.array([x, float(h0 + (h1-h0)*(ix-int(ix))) + 52.0, -96.0])
        return SimpleNamespace(eye=eye, planes=hold.planes, focal=hold.focal,
                               offset=hold.offset - hold.planes @ (eye-hold.eye))

    def solve(f):
        cam = pose(f)
        xz = cam.eye[[0, 2]]
        lead = np.clip((xz - pose(f-1).eye[[0, 2]]) * 60, -32, 32)
        def tiles(x):
            return np.clip(((x + 512) / 32).astype(int), 0, 31)
        keep = (*(-512+32*np.maximum(0, tiles(xz+np.minimum(lead, 0)-256)-2)),
                *(-512+32*np.minimum(32, tiles(xz+np.maximum(lead, 0)+256)+3)))
        return oracle.plan(cam, keep, 15000, "strip")[1]

    for f in (0, 121, 500, 1080, 1190, 1320, 1499):
        if solve(f) != frozen[f]:
            raise ValueError(f"Independent oracle disagrees with frozen targets at frame {f}")
    rows = frozen + [frozen[-1]]*(1920-len(frozen)) + [solve(f) for f in range(1920, 2400)]
    path = work / "restart-targets.csv.gz"
    with gzip.open(path, "wt", newline="") as out:
        w = csv.writer(out)
        w.writerow(("frame", "visibleNodeAndMask"))
        for i, wanted in enumerate(rows):
            w.writerow((i, " ".join(f"{n}:{m}" for n, m in sorted(wanted.items()))))
    print(f"Verified the original target samples and extended the hold and return leg: {path}")


def coverage(nodes, versions, wanted):
    finer = {a for node in nodes for a in deadlines3.ancestors(node)}
    return {i for i, m in wanted.items() if i in finer or (i in nodes and versions[i] & ~m == 0)}


def audit(work, run):
    target_file = work / "restart-targets.csv.gz"
    wanted = load_targets(target_file)
    out = run / "spatial"
    deadlines3.main(run, target_file, out)
    n, events, mask = deadlines3.read(run)
    with gzip.open(run / "guest/frames.csv.gz", "rt") as f:
        frames = list(csv.DictReader(f))
    times = np.cumsum([int(r["clock_period"]) for r in frames], dtype="int64") / 294912
    with gzip.open(out / "episodes.csv.gz", "rt") as f:
        episodes = list(csv.DictReader(f))
    versions = {0: 0}
    old_cut = set()
    published = []
    funding = None
    for f in range(n):
        before = coverage(old_cut, versions, wanted[f])
        group = funding
        for kind, node, gen, birth, detail in events[f]:
            if kind in (4, 10):
                versions[node] = detail & 15
            if kind == 52:
                group = funding = (node, gen, f)
            if kind == 53 and funding and node == funding[0]:
                funding = None
        new_cut = set(mask(f, 2))
        if f >= 1920 and int(frames[f]["q_cutHash"]):
            change = int(frames[f]["q_cutHash"])
            after = coverage(set(mask(f, 3)), versions, wanted[f])
            changed_cut = coverage(new_cut, versions, wanted[f])
            published.append(dict(frame=f, kind="merge" if change >> 31 else "split",
                                  parent=(change & 0x7fffffff)-1, funding=group[:2] if group else None,
                                  fundingStart=group[2] if group else None,
                                  gainedDrawn=sorted(after-before), lostCut=sorted(before-changed_cut)))
        old_cut = new_cut
    for i, row in enumerate(published):
        group = row["funding"]
        row["fundedDelivery"] = None
        if group and row["parent"] == group[1]:
            for other in published[i+1:]:
                if other["funding"] != group or other["fundingStart"] != row["fundingStart"]:
                    break
                if other["parent"] == group[0] and other["gainedDrawn"]:
                    row["fundedDelivery"] = other["frame"]
                    break
    first = next((r["frame"] for r in published if r["gainedDrawn"] or r["fundedDelivery"]), None)
    def window(lo, hi):
        overlap = [e for e in episodes if e["held30"] == "True" and int(e["birth"]) < hi
                   and int(e["end"]) > lo]
        pending = [e for e in overlap if not e["first"] or int(e["first"]) >= lo]
        served = [e for e in pending if e["first"] and int(e["first"]) < hi]
        return dict(frames=[lo, hi-1], persistentEpisodes=len(overlap),
                    alreadyDelivered=len(overlap)-len(pending), persistentPendingOrNew=len(pending),
                    firstDelivered=len(served), within30=sum(e["within30"] == "True" for e in served),
                    within30ByEnd=sum(e["within30"] == "True" and int(e["first"]) < hi for e in overlap),
                    deliveredByEnd=len(overlap)-len(pending)+len(served),
                    guestMs=float(times[hi-1]-times[lo-1]), peakQueue=max(int(r["q_queue"]) for r in frames[lo:hi]),
                    reads=sum(int(r["q_realReads"]) for r in frames[lo:hi]))
    cut1919 = mask(1919, 2)
    result = dict(firstUseful=first, publications=published, cutAt1919=cut1919, drawnAt1919=mask(1919, 3),
                  readyPublishedAt1919=mask(1919, 1),
                  residencyAt1919={k:int(frames[1919][k]) for k in ("q_liveBytes","q_retiredBytes",
                                     "q_ready","q_retiring","q_queue","q_revision")},
                  hold=window(1800, 1920), restart120=window(1920, 2040),
                  restart480=window(1920, 2400))
    (out / "restart.json").write_text(json.dumps(result, indent=2) + "\n")
    print(run, first, result["restart120"], result["restart480"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("capture", type=Path, nargs="?")
    a = parser.parse_args()
    if a.capture:
        audit(a.work, a.capture)
    else:
        targets(a.work)
