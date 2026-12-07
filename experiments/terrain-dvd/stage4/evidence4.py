"""Collect portable receipts, host checks, profile windows and independent rich/GS evidence."""
import argparse
import configparser
import csv
import gzip
import shutil
from pathlib import Path

from aggregate4 import HZ, ROUTES, dist, read, save, sha
import numpy as np


def copy(source, destination):
    destination.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(source, destination)


def receipt(run):
    data = read(run / "guest/run.json")
    assert data["passed"] and not data["hostfs"] and data["pine_entry"]["matches_elf"]
    return {k: data[k] for k in ("passed", "hostfs", "physical_drive", "payload_sha256",
            "image_sha256", "embedded_elf", "pine_entry", "pcsx2_sha256", "payloads", "execution_marker")}


def copy_rich(run, destination):
    evidence = receipt(run)
    binary = run / "guest/payload.bin"
    assert sha(binary) == evidence["payload_sha256"]
    save(destination / "receipt.json", evidence)
    for name in ("STAGE2.CFG", "QTEST.CFG"):
        copy(run / name, destination / name)
    # Rich QDR1 also holds cut and operation events needed to replay the audit.
    with binary.open("rb") as src, gzip.open(destination / "trace.bin.gz", "wb", compresslevel=6) as out:
        shutil.copyfileobj(src, out)
    for name in ("events.csv.gz", "lifetimes.json.gz", "stream.json"):
        copy(run / "derived" / name, destination / name)


def profile(work, out):
    for route, lower, upper in (("central", 3654, 3662), ("legacy", 9591, 9602)):
        rows = []
        compare = ("q_cutHash", "q_drawHash", "q_records", "q_queue", "q_liveBytes", "q_revision")
        for arm in ("baseline-hot", "profile-runs"):
            run = work / arm / (route + "-hot")
            with gzip.open(run / "guest/frames.csv.gz", "rt") as f:
                frames = list(csv.DictReader(f))
            assert len(frames) > upper
            peaks = {}
            for col in ("q_select", "q_prepare", "q_submit", "clock_end", "clock_loop"):
                ticks = [int(f[col]) for f in frames[1:]]
                maximum = max(ticks)
                peaks[col] = {"ms": maximum / HZ, "frame": ticks.index(maximum) + 1}
            for i in range(lower, upper + 1):
                rows.append(dict(arm=arm, frame=i, **{c:int(frames[i][c]) for c in compare},
                                 **{c:int(frames[i][c]) / HZ for c in peaks}))
            save(out / "profile" / "S3b" / route / (arm + ".json"),
                 {"receipt": receipt(run), "frames": len(frames), "postMaxima": peaks})
        save(out / "profile" / "S3b" / route / "hot-guest-ms.json", rows)


def compact_inputs(work, stage3, out):
    controls = out / "controls"
    paths = read(controls / "inputs.json")
    rel = {}
    for original, digest in paths.items():
        name = original.replace("\\", "/")
        # These are labels in the original source freeze, including when analyzed on Linux.
        pieces = name.split("/")
        if "Documents" in pieces:
            key = "/".join(pieces[pieces.index("Documents") + 2:])
            rel["workspace/" + key] = digest
        elif "Temp" in pieces:
            rel["lineage/" + "/".join(pieces[pieces.index("Temp") + 1:])] = digest
        else:
            raise ValueError(f"Unknown source manifest label {original}")
    assert len(rel) == len(paths)
    save(out / "inputs/source-sha256.json", rel)
    old = read(controls / "git.json")
    save(out / "inputs/source-state.json", {k: {v: item[v] for v in ("head", "branch", "stagedPatchSha256", "unstagedPatchSha256")}
                                           | {"localStatusEntries": len(item["status"])} for k, item in old.items()})
    for arm, directory in (("S2b", None), ("S3b", None), ("final-measured", "build-final-r1")):
        manifest = read((work / directory / "manifest.json") if directory else controls / f"{arm}-manifest.json")
        manifest.pop("commands")
        save(out / "inputs" / (arm + "-build.json"), manifest)
        generator = work / "overlay-final/materialized.json" if directory else controls / (arm + "-generator.json")
        copy(generator, out / "inputs" / (arm + "-generator.json"))
    for speed in (20, 40):
        copy(stage3 / "deadlines" / f"targets-{speed}.csv.gz", out / "deadlines" / f"targets-{speed}.csv.gz")
    ini = configparser.RawConfigParser(interpolation=None, strict=False)
    ini.optionxform = str
    ini.read(work / "matched/S2b/central-1/guest/settings.ini", encoding="utf-8-sig")
    config = {section: {k: v for k, v in ini[section].items() if "\\" not in v and "/" not in v}
              for section in ini.sections() if section in ("EmuCore", "Framerate") or section.startswith("EmuCore/")}
    save(out / "inputs/pcsx2-profile.json", config)
    copy(stage3 / "stability/Q2/hold.json", out / "stability/historical-Q2/hold.json")
    copy(stage3 / "stability/Q2/witness.json", out / "stability/historical-Q2/witness.json")
    copy(stage3 / "stability/checkpoint.txt", out / "stability/checkpoint.txt")


def host(work, stage3, out):
    for label, src in (("host/fixtures.json", "host/final/host.json"), ("host/safety.json", "safety/final/checks.json"),
                       ("host/cold-equivalence.json", "audit-final/audit.json"), ("host/bounded-cache.json", "cache-tests/final/cache.json")):
        copy(work / src, out / label)
    for case in range(6):
        copy(work / f"host/final/case-{case}.csv.gz", out / f"host/case-{case}.csv.gz")
    copy(work / "scale/final/shared-methods.json", out / "scaling/shared-methods.json")
    copy(stage3 / "scaling/S2/scaling.json", out / "scaling/S2b.json")
    scaling = read(work / "scale/final/scaling.json")
    assert len(scaling) == 12
    for case in scaling:
        stem = case["case"]
        path = work / "scale/final" / (stem + ".csv.gz")
        copy(path, out / "scaling" / (stem + ".csv.gz"))
        copy(work / "scale/final" / (stem + ".csv.cut"), out / "scaling" / (stem + ".cut"))
        with gzip.open(path, "rt") as f:
            frames = list(csv.DictReader(f))
        assert len(frames) == case["frames"] == 1280
        fields = ("proofHits", "proofMisses", "evictions", "revisionChanges", "dependencySteps")
        case["proofCounters"] = {k: sum(int(r[k]) for r in frames) for k in fields}
    save(out / "scaling/final.json", scaling)


def extra_control(work, out):
    rows = []
    for route in ROUTES:
        for i in (1, 2, 3):
            run = work / "cold/S2b" / f"{route}-{i}"
            rec = receipt(run)
            qdr = read(run / "guest/pilot-summary.json")
            with gzip.open(run / "guest/frames.csv.gz", "rt") as src:
                frames = list(csv.DictReader(src))
            ledgers = {f: np.array([int(r[f]) for r in frames[1:]]) for f in ("q_select", "q_prepare", "clock_loop", "clock_stall")}
            work_ticks = ledgers["clock_loop"] - (ledgers["clock_stall"] if route.startswith("pace") else 0)
            rows.append({"boot": run.name, "frames": qdr["header"]["rows"],
                         "select": dist(ledgers["q_select"]), "prepare": dist(ledgers["q_prepare"]),
                         "work": dist(work_ticks), "elf": rec["embedded_elf"]["sha256"], "iso": rec["image_sha256"]})
    save(out / "profile/uninstrumented-S2b.json", rows)


def captures(work, out, arm):
    for tag in ("stop-resume", "rich-central", "rich-legacy", "rich-pace20", "rich-pace40"):
        copy_rich(work / "runs" / arm / tag, out / "runtime" / arm / tag)
    if arm == "final":
        copy_rich(work / "runs/final/delayed-fault", out / "runtime/final/delayed-fault")
        copy_rich(work / "runs/fault-long-final/fault-recovery", out / "runtime/final/fault-recovery")
        copy_rich(work / "runs/extra-final/restart-extra", out / "runtime/final/restart-extra")
    for route in ("central", "legacy"):
        evidence = receipt(work / "film" / arm / ("strip-GS-" + route))
        d = read(out / "quality" / arm / "GS-cuts" / route / "guest-depth.json")
        assert evidence["payload_sha256"] == d["sourceTrace"] and evidence["image_sha256"] == d["iso"]
        save(out / "quality" / arm / "GS-cuts" / route / "receipt.json", evidence)


def ram(work, stage3, out):
    for label, directory in (("S2b", stage3 / "ram/S2b/ledger"), ("final", work / "ram/final/ledger")):
        for name in ("high-water.json", "paired.json", "long-strip-ledger.csv.gz"):
            copy(directory / name, out / "ram" / label / name)
    for label in ("long-strip", "long-zero"):
        run = work / "ram/final/runs" / label
        save(out / "ram/final" / (label + "-receipt.json"), receipt(run))
        for path in (run / "guest").glob("*frames.csv.gz"):
            copy(path, out / "ram/final" / (label + "-" + path.name))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("stage3", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("check", choices=("controls", "host", "S2b", "final", "ram", "all"))
    args = parser.parse_args()
    w, last, out = args.work, args.stage3, args.out
    if args.check in ("all", "controls"):
        compact_inputs(w, last, out)
        profile(w, out)
        extra_control(w, out)
    if args.check in ("all", "host"):
        host(w, last, out)
    for arm in ("S2b", "final"):
        if args.check in ("all", arm):
            captures(w, out, arm)
    if args.check in ("ram", "all"):
        ram(w, last, out)


if __name__ == "__main__":
    main()
