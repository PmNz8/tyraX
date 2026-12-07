"""Pack the matched light series and calculate per-boot, pooled and conditional clocks.

All observations retain integer EE ticks. Frame zero of every cold boot is kept
separately. Consecutive threshold violations cannot span two boot boundaries.
"""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

import metrics

ROUTES = {"legacy": 9780, "central": 8220, "pace20": 1500, "pace40": 1500}
HZ = 294912
CLOCKS = {
    "select": "q_select", "prepare": "q_prepare", "submit": "q_submit",
    "fullLoop": "clock_loop", "endFrame": "clock_end", "presentWait": "clock_stall",
    "period": "clock_period", "decodeAtom": "q_maxAtom",
    "service": "pl_service", "singleExact": "pl_maxOperation",
}
VOLUMES = ("q_splits", "q_merges", "q_cancels", "q_realReads", "q_readBytes",
           "q_geometryDone", "q_firstDraw", "q_cacheHits", "q_visited", "q_overTime", "q_overGeom")
TAIL_SCALARS = {"pl_service", "pl_maxOperation"}
CONDITIONS = ("miss", "invalidation", "hitOnly", "noQuery")
THRESHOLDS = (("planner", 1), ("planner", 2), ("work", 10), ("service", 0.5))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def extract(run, dest):
    """Retain every QDR1 and PLC4 field, joined by its sequential simulation frame."""
    rows = metrics.read_rows(run / "guest/frames.csv.gz")
    binary = run / "guest/payload.bin"
    tail = metrics.light(binary)
    fields = list(metrics.FIELDS)
    receipt = read(run / "guest/run.json")
    route = run.name.split("-")[0]
    assert receipt["passed"] and not receipt["hostfs"] and receipt["pine_entry"]["matches_elf"]
    assert sha(binary) == receipt["payload_sha256"]
    assert len(rows) == len(tail) == ROUTES[route]
    dest.mkdir(parents=True, exist_ok=True)
    cfg = (run / "STAGE2.CFG").read_text().split()
    paced = cfg[6] == "0"
    assert paced == route.startswith("pace")
    with gzip.open(dest / "frames.csv.gz", "wt", encoding="ascii", newline="", compresslevel=6) as out:
        writer = csv.writer(out)
        writer.writerow(["frame", *rows[0], *("pl_" + f for f in fields)])
        writer.writerows((i, *row.values(), *map(int, counters))
                         for i, (row, counters) in enumerate(zip(rows, tail)))
    provenance = {k: receipt[k] for k in ("image_sha256", "embedded_boot_name", "embedded_elf",
                  "pcsx2_sha256", "payloads", "hostfs", "execution_marker",
                  "pine_entry", "payload_sha256", "passed", "physical_drive")}
    provenance.update(frames=len(rows), paced=paced, stage2=cfg,
                      qtest=(run / "QTEST.CFG").read_text().split(),
                      originalFrameCsvSha256=sha(run / "guest/frames.csv.gz"),
                      fields=fields)
    save(dest / "receipt.json", provenance)


def load_run(dest):
    receipt = read(dest / "receipt.json")
    with gzip.open(dest / "frames.csv.gz", "rt", encoding="ascii") as f:
        reader = csv.reader(f)
        keys = next(reader)
        matrix = np.array(list(reader), dtype=np.int64)
    series = dict(zip(keys, matrix.T))
    assert np.array_equal(series["frame"], np.arange(receipt["frames"]))
    ticks = {k: series[v] for k, v in CLOCKS.items()}
    assert np.all(ticks["service"] <= ticks["prepare"])
    ticks["planner"] = ticks["select"] + ticks["prepare"] - ticks["service"]
    ticks["work"] = ticks["fullLoop"] - (ticks["presentWait"] if receipt["paced"] else 0)
    assert np.all(ticks["work"] >= 0)
    masks = {"miss": series["pl_misses"] > 0, "invalidation": series["pl_invalidations"] > 0,
             "hitOnly": (series["pl_hits"] > 0) & (series["pl_misses"] == 0),
             "noQuery": series["pl_queries"] == 0}
    columns = {k: series[k] for k in VOLUMES}
    columns.update({k: v for k, v in series.items() if k.startswith("pl_") and k not in TAIL_SCALARS})
    peaks = {"realTriangles": series["clock_stride1"], "queue": series["q_queue"],
             "records": series["q_records"]}
    return dest.name, ticks, masks, columns, peaks


def dist(ticks):
    if not len(ticks):
        return None
    return dict(zip(("p50", "p95", "p99", "max"),
                    map(float, np.percentile(ticks / HZ, (50, 95, 99, 100)))))


def joined(vectors):
    return np.concatenate(vectors)


def statistics(runs):
    flat = {key: joined([r[1][key][1:] for r in runs]) for key in runs[0][1]}
    conditions = {key: joined([r[2][key][1:] for r in runs]) for key in CONDITIONS}
    start = {key: dist(np.array([r[1][key][0] for r in runs])) for key in flat}
    thresholds = {}
    for key, limit in THRESHOLDS:
        masks = [r[1][key][1:] > limit * HZ for r in runs]
        thresholds[f"{key}>{limit}ms"] = {
            "frames": sum(int(np.count_nonzero(mask)) for mask in masks),
            "longestRun": max(metrics.longest(mask) for mask in masks)}
    peaks = {}
    for key in runs[0][4]:
        value, name, frame = max((int(v.max()), r[0], int(v.argmax()))
                                 for r in runs for v in [r[4][key]])
        peaks[key] = {"value": value, "boot": name, "frame": frame}
    hottest = {}
    for key in flat:
        value, name, frame = max((int(v[1:].max()), r[0], int(v[1:].argmax()) + 1)
                                 for r in runs for v in [r[1][key]])
        hottest[key] = {"boot": name, "frame": frame, "ms": value / HZ}
    return {
        "boots": [r[0] for r in runs], "postFrames": len(flat["planner"]),
        "ms": {k: dist(v) for k, v in flat.items()}, "startMs": start, "peaks": peaks,
        "maxima": hottest, "exceedances": thresholds,
        "condition": {key: {"frames": int(mask.sum()), "plannerMs": dist(flat["planner"][mask])}
                      for key, mask in conditions.items()},
        "postCounters": {k: sum(int(r[3][k][1:].sum()) for r in runs) for k in runs[0][3]}}


def summarize(data, arm):
    dest = data / "timing" / arm
    groups = {}
    all_runs = []
    hot = []
    for route, n in ROUTES.items():
        runs = [load_run(dest / f"{route}-{i}") for i in (1, 2, 3)]
        assert all(len(r[1]["planner"]) == n for r in runs)
        for run in runs:
            stat = statistics([run])
            save(dest / run[0] / "summary.json", stat)
            frames = {0, *[x["frame"] for x in stat["maxima"].values()]}
            if route in ("legacy", "central"):
                frames.update(range(9591, 9603) if route == "legacy" else range(3654, 3663))
            frames = sorted({j for i in frames for j in range(max(0, i-2), min(n, i+3))})
            hot.extend({"boot": run[0], "frame": i,
                        **{k: int(v[i]) for k, v in run[1].items()},
                        **{k: int(v[i]) for k, v in run[3].items()},
                        **{k: int(v[i]) for k, v in run[4].items()}} for i in frames)
        groups[route] = statistics(runs)
        all_runs.extend(runs)
    groups["all"] = statistics(all_runs)
    save(dest / "summary.json", groups)
    with gzip.open(dest / "hot-ticks.csv.gz", "wt", encoding="ascii", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=hot[0])
        writer.writeheader()
        writer.writerows(hot)
    print(f"{arm}: {groups['all']['postFrames']} post-start frames; planner {groups['all']['ms']['planner']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--arm", choices=("S2b", "final"), required=True)
    parser.add_argument("--matched", type=Path,
                        help="Directory containing S2b and final raw runs. Omit to use the archived integer series.")
    args = parser.parse_args()
    if args.matched:
        for route in ROUTES:
            for i in (1, 2, 3):
                name = f"{route}-{i}"
                extract(args.matched / args.arm / name, args.out / "timing" / args.arm / name)
    summarize(args.out, args.arm)


if __name__ == "__main__":
    main()
