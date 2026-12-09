"""Verify and package the measured DVD pilot, its raw clocks and its independent smoke."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import numpy as np
import PIL

from pilot import ARMS, HERE, STAGE4, directory_hash, portable
from read_journal import read as decode_guest

sys.path.insert(0, str(STAGE4.parent / "stage2runtime"))
from audit_stream import box

BASE = "161efdc45e34ca39b1637fd2746aa00615eeba08"
HZ = 294912
read = portable.read
sha = portable.sha


def git(root, *args):
    return subprocess.check_output(["git", "-c", f"safe.directory={root.as_posix()}",
                                    "-C", root, *args], text=True).strip()


def rows(path):
    with gzip.open(path, "rt") as source:
        return list(csv.DictReader(source))


def clocks(case, overruns, label):
    records = rows(case / "guest/frames.csv.gz")
    costs = rows(case / "clock/planner.csv.gz")
    summary = read(case / "clock/summary.json")
    assert len(records) == len(costs) == summary["frames"]
    groups = {name: [] for name in ("miss", "invalidation", "hitOnly", "noQuery")}
    restart = {key: 0 for key in ("atoms", "abandoned", "deferred", "invalidations",
                                  "q_realReads", "q_geometryDone", "q_splits", "q_merges")}
    hot = []
    for frame, (row, cost) in enumerate(zip(records, costs)):
        if not frame:
            continue
        assert int(cost["frame"]) == frame
        planner = int(row["q_select"]) + int(row["q_prepare"]) - int(cost["service"])
        wait = int(row["clock_stall"]) if summary["paced"] else 0
        work = int(row["clock_loop"]) - wait
        assert planner == int(cost["plannerTicks"]) and work == int(cost["workTicks"])
        miss = int(cost["misses"]) > 0
        if miss:
            groups["miss"].append(planner)
        if int(cost["invalidations"]):
            groups["invalidation"].append(planner)
        if int(cost["hits"]) and not miss:
            groups["hitOnly"].append(planner)
        if not int(cost["queries"]):
            groups["noQuery"].append(planner)
        if 1920 <= frame < 2040:
            for name in restart:
                restart[name] += int(row.get(name, cost.get(name, 0)))
        if work > 10 * HZ:
            hot.append(frame)
            overruns.writerow([label, frame, work, planner, row["q_select"], row["q_prepare"],
                               cost["service"], row["q_submit"], row["clock_end"], row["clock_stall"],
                               int(row["clock_end"])-int(row["clock_stall"]), row["q_realReads"]])
    assert len(hot) == summary["over10Work"]
    def dist(values):
        if not values:
            return {"n": 0}
        return dict(n=len(values), p99=float(np.percentile(values, 99)/HZ), max=max(values)/HZ)

    return dict(frames=len(records)-1, planner=summary["distribution"]["planner"],
                slices={name: dist(values) for name, values in groups.items()},
                work=summary["distribution"]["work"], over10=len(hot),
                over10Frames=hot if len(hot) <= 24 else "see overruns.csv",
                peakSubmitted=summary["peakTriangles"], restart120=restart if len(costs) == 2400 else None,
                guestMs=sum(int(r["clock_period"]) for r in records[1:])/HZ)


def settings(path):
    # Keep the effective emulator settings needed to reproduce CPU and GS behaviour.
    selected = []
    keep = False
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("["):
            keep = line.startswith("[EmuCore") or line in ("[Framerate]", "[SPU2/Output]")
        if keep:
            selected.append(line)
    return "\n".join(selected) + "\n"


def verify(case, identity, manifest):
    receipt = read(case / "guest/run.json")
    assert receipt["passed"] and not receipt["hostfs"] and receipt["pine_entry"]["matches_elf"]
    assert receipt["pcsx2_sha256"] == manifest["pcsx2"]
    assert receipt["embedded_elf"]["sha256"] == identity["strippedELF"]
    assert sha(case / "test.iso") == receipt["image_sha256"] == read(case / "test.layout.json")["sha256"]
    assert sha(case / "guest/payload.bin") == receipt["payload_sha256"]
    for name in ("QINDEX.BIN", "QGEOM.BIN"):
        assert receipt["payloads"][name]["sha256"] == manifest["files"]["R16/"+name]["sha256"]
    return dict(iso=receipt["image_sha256"], elf=identity["strippedELF"], payload=receipt["payload_sha256"],
                settingsSHA256=sha(case / "guest/settings.ini"))


def history(case):
    data = read(case / "spatial/restart.json")
    episodes = rows(case / "spatial/episodes.csv.gz")
    held = [e for e in episodes if e["held30"] == "True"]
    served = [e for e in held if e["first"]]
    frames = rows(case / "guest/frames.csv.gz")
    return dict(publishedAt1919=len(data["cutAt1919"]), drawnAt1919=len(data["drawnAt1919"]),
                residency=data["residencyAt1919"], terminal=data["hold"],
                terminalPublications=read(case / "restart.json")["terminal"]["publicationFrames"],
                restart120=data["restart120"], restart480=data["restart480"],
                firstPublication=next(iter(data["publications"]), None), firstUseful=data["firstUseful"],
                extendedEpisodes=dict(held=len(held), within30=sum(e["within30"] == "True" for e in held),
                                      ever=len(served), missed=len(held)-len(served),
                                      successfulP95ms=float(np.percentile([float(e["delayMs"]) for e in served], 95))),
                peakLiveBytes=max(int(r["q_liveBytes"]) for r in frames))


def slot_witness(cut, target):
    # Independent check from the captured squares. Count all mandatory second-ring
    # prerequisites, even if the bounded guest picked just one on a side.
    tiles = {node: box(node) for node in cut}

    def neighbours(node):
        x, z, width = tiles[node]
        for other, (u, v, size) in tiles.items():
            vertical = (x+width == u or u+size == x) and max(z, v) < min(z+width, v+size)
            horizontal = (z+width == v or v+size == z) and max(x, u) < min(x+width, u+size)
            if vertical or horizontal:
                yield other, size - width

    coarse = {i for i, delta in neighbours(target) if delta > 0}
    earlier = {i for n in coarse for i, delta in neighbours(n) if delta > 0}
    finer = {i for i, delta in neighbours(target) if delta < 0}
    required = len(cut) + int(0 not in cut) + 4 + 3*len(coarse | earlier) + len(finer)
    return dict(target=target, leaves=len(cut), coarser=sorted(coarse), secondRing=sorted(earlier),
                finer=sorted(finer), minimumSlots=required)


def verify_bounds(case):
    _, _, masks = decode_guest(case)
    witnesses = {}
    with gzip.open(case / "journal/events.jsonl.gz", "rt") as source:
        for row in map(json.loads, source):
            if row["event"] != "slotBound":
                continue
            frame = row["frame"]
            cut = tuple(masks(frame-1, 2))
            key = cut, row["target"]
            if key not in witnesses:
                witnesses[key] = dict(firstFrame=frame, count=0, **slot_witness(*key))
            checked = witnesses[key]
            assert checked["leaves"] == row["leaves"] and checked["minimumSlots"] > row["limit"] == 64
            checked["lastFrame"] = frame
            checked["count"] += 1
    return list(witnesses.values())


def main(work, fresh, checkout, out, ps2dev):
    out.mkdir(exist_ok=True, parents=True)
    fixtures = STAGE4 / "fixtures/inputs.json"
    manifest = read(fixtures)
    assert len(manifest["files"]) == 137
    assert sha(fixtures.parent / manifest["archive"]) == manifest["archiveSHA256"]
    assert git(checkout, "status", "--porcelain") == ""
    assert not git(portable.REPO, "diff", "--name-only", BASE, "--", "experiments/terrain-dvd",
                   "src/iso9660.cpp", "src/iso9660.hpp")
    producer = git(checkout, "rev-parse", "HEAD")
    sources = {}
    for file in sorted(HERE.iterdir()):
        if file.suffix in (".py", ".inc") and file.name != "evidence.py":
            content = file.read_bytes().replace(b"\r\n", b"\n")
            other = checkout / file.relative_to(portable.REPO)
            assert content == other.read_bytes().replace(b"\r\n", b"\n")
            sources[file.name] = hashlib.sha256(content).hexdigest()
    metadata = dict(base=BASE, frozenProducer="775d87c9ff4035815e4fcbcd79c0be9b144552c6",
                    cleanReproductionCommit=producer, cleanReproductionStatus="clean",
                    sourceLF=sources, stage4ManifestSHA256=sha(fixtures), prepared=read(work/"prepared.json"),
                    freshPrepared=read(fresh/"prepared.json"), eeCompiler="GCC 15.2.0", pcsx2="2.8.2",
                    python=sys.version, numpy=np.__version__, pillow=PIL.__version__,
                    stage4Matched={k: portable.GUEST_ELFS[k] for k in ("S2b", "final")},
                    discCases={}, pilot={}, imageSections={})
    for folder in (work, fresh):
        assert read(folder/"prepared.json")["archive"] == manifest["archiveSHA256"]
    inventory = {}
    extra = {}
    overruns = io.StringIO(newline="")
    writer = csv.writer(overruns)
    writer.writerow(("case", "frame", "workTicks", "plannerTicks", "select", "prepare", "service",
                     "submit", "endRaw", "stall", "endMinusStall", "realReads"))

    def capture(folder, arm, measure, boot, prefix):
        dest = folder / "pilot5" / arm / measure / f"boot-{boot}"
        identity = read(dest / "pilot.json")
        assert (identity["arm"], identity["measure"], identity["coldBoot"]) == (arm, measure, boot)
        assert identity["inputs"] == manifest["archiveSHA256"]
        assert identity["cases"] == read(dest / "plan.json")
        assert identity["frozenTimingELF"] == portable.GUEST_ELFS["S2b" if arm == "S2b64" else "final"]
        family = measure if measure in ("gs", "journal") else "extended"
        label = f"{arm}-{family}-" + identity["overlaySHA256"][:16]
        assert directory_hash(folder/"stage5-overlays"/label) == identity["overlaySHA256"]
        build = folder / ("build-" + label)
        assert sha(build/"bin/t2m.elf") == identity["strippedELF"] == read(build/"manifest.json")["elf_sha256"]
        if measure == "history" and boot == 1:
            size = ps2dev / "ee/bin/mips64r5900el-ps2-elf-size.exe"
            line = subprocess.check_output([size, build / "bin/t2m.elf.sym"], text=True).splitlines()[1]
            metadata["imageSections"][arm] = dict(zip(("text", "data", "bss"), map(int, line.split()[:3])))
        inventory[f"{prefix}/builds/{label}.json"] = build / "manifest.json"
        for name in ("pilot.json", "plan.json"):
            inventory[f"{prefix}/{arm}/{measure}/boot-{boot}/{name}"] = dest / name
        answer = {}
        for entry in identity["cases"]:
            case = dest / entry["name"]
            key = f"{prefix}/{arm}/{measure}/boot-{boot}/{case.name}"
            metadata["discCases"][key] = verify(case, identity, manifest)
            extra[f"{key}/guest/emulation.ini"] = settings(case / "guest/settings.ini")
            for p in case.rglob("*"):
                if p.is_file() and p.suffix.lower() in (".json", ".gz", ".log", ".cfg", ".txt", ".bin", ".png"):
                    if p.suffix.lower() == ".bin" and p.name != "payload.bin":
                        raise ValueError(f"Unexpected binary in capture: {p}")
                    inventory[key + "/" + p.relative_to(case).as_posix()] = p
            if measure in ("clock", "smoke"):
                answer[case.name] = clocks(case, writer, key)
            elif measure == "gs":
                answer = read(case / "decoded/depth.json")
                assert answer["frame"] == 1188 and answer["disc"] == metadata["discCases"][key]["iso"]
            else:
                audit = read(case / "derived/stream.json")
                assert all(audit[k] for k in ("allCover", "balanced", "allSubmittedCostsMatch"))
                frames = rows(case / "guest/frames.csv.gz")
                answer[case.name] = dict(verifiedCuts=audit["verifiedCuts"],
                                         peakQueue=max(int(r["q_queue"]) for r in frames),
                                         guestMs=sum(int(r["clock_period"]) for r in frames[1:])/HZ)
                if case.name == "restart":
                    answer[case.name].update(history(case))
                if measure == "journal":
                    diag = read(case / "journal/summary.json")
                    assert not diag["baseDropped"] and not diag["diagnosticDropped"]
                    answer[case.name]["diagnostic"] = diag
                    if arm == "S5":
                        proofs = verify_bounds(case)
                        assert sum(r["count"] for r in proofs) == diag["events"]["slotBound"]
                        extra[f"{key}/journal/bound-witnesses.json"] = json.dumps(proofs, indent=2)
        return answer

    for arm in ARMS:
        for boot in ((1, 2) if arm in ("S2b64", "S5") else (1,)):
            reports = {m: capture(work, arm, m, boot, "pilot") for m in ("history", "gs", "clock")}
            if arm != "S2b64" and boot == 1:
                reports["journal"] = capture(work, arm, "journal", boot, "pilot")
            metadata["pilot"][f"{arm}-{boot}"] = reports
    metadata["freshSmoke"] = capture(fresh, "S5", "smoke", 1, "fresh")
    candidate = metadata["discCases"]["pilot/S5/clock/boot-1/restart"]["elf"]
    assert metadata["discCases"]["fresh/S5/smoke/boot-1/central-smoke"]["elf"] == candidate
    for p in (work / "pilot5/host").rglob("*"):
        if p.is_file() and (p.suffix in (".json", ".gz") or p.name == "checkpoint.txt"):
            inventory[p.relative_to(work/"pilot5").as_posix()] = p
    for build in ("protected-S2b", "protected-S3b", "S2b", "final"):
        inventory[f"controls/{build}.json"] = work / f"build-{build}/manifest.json"
    inventory["controls/smoke.json"] = work / "smoke/central-smoke/guest/run.json"
    inventory["restart-targets.csv.gz"] = work / "restart-targets.csv.gz"
    extra["overruns.csv"] = overruns.getvalue()
    portable.write(out / "summary.json", metadata)
    inventory["summary.json"] = out / "summary.json"
    for arm in ("S2b64", "S5"):
        shot = work / "pilot5" / arm / "gs/boot-1/legacy/decoded/legacy-1188.png"
        shutil.copyfile(shot, out / f"{arm}-1188.png")
    archive = out / "measurements.zip"
    digests = []
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name in sorted(set(inventory) | set(extra)):
            data = extra[name].encode() if name in extra else inventory[name].read_bytes()
            z.writestr(name, data)
            digests.append(hashlib.sha256(data).hexdigest() + "  " + name)
        z.writestr("SHA256SUMS", "\n".join(digests)+"\n")
    with zipfile.ZipFile(archive) as z:
        for line in z.read("SHA256SUMS").decode().splitlines():
            fingerprint, name = line.split("  ", 1)
            assert hashlib.sha256(z.read(name)).hexdigest() == fingerprint
    files = [archive, out / "summary.json", out / "S2b64-1188.png", out / "S5-1188.png"]
    (out / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.name}\n" for p in files), newline="\n")
    print(len(metadata["discCases"]), "optical captures,", len(digests), "verified files,", archive.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "fresh", "checkout", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--ps2dev", type=Path, required=True)
    args = parser.parse_args()
    main(args.work.resolve(), args.fresh.resolve(), args.checkout.resolve(), args.out.resolve(), args.ps2dev)
