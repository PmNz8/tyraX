"""Boot one Stage 5 comparison at a time using the pinned Stage 4 DVD kit."""

import argparse
import hashlib
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STAGE4 = HERE.parent / "terrain-dvd" / "stage4"
sys.path.insert(0, str(STAGE4))
import portable
from compose4 import once
from validation4 import extend
import journal


CONTROLS = ("S2b64", "S4", "S4-sync-assessment")
ARMS = (*CONTROLS, "S5")
GUARD = """while(owns && sliceAtoms<atomLimit && sliceTicks<tickLimit &&
        (sliceAtoms==0 || planner_counts::timer()-planStarted<211000)){"""
SYNC = """unsigned diagnosticAtoms=0;
  while(owns){
    // At most one split/donor and one pass over the leases per proof step.
    // Exceeding this bound is a diagnostic failure, never a feasibility denial.
    if(++diagnosticAtoms>(Certificate::maxSteps+1)*(maxSlots+2)+1){
#ifndef STAGE3_HOST
      fail(95);
#endif
      std::abort();
    }"""


def directory_hash(root):
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(bytes.fromhex(portable.sha(path)))
    return digest.hexdigest()


def guest(run, arm, measure):
    source = run.w / ("matched-S2b" if arm == "S2b64" else "light-final")
    overlays = run.w / "stage5-overlays"
    overlays.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=overlays) as tmp:
        # All three guests replay the exact same 480-frame extension after the hold.
        overlay = Path(tmp) / "extended"
        extend(source, overlay)
        if arm == "S4-sync-assessment":
            proof = overlay / "proof.inc"
            proof.write_text(once(proof.read_text(), GUARD, SYNC), encoding="utf-8", newline="\n")
        if arm == "S5":
            proof = overlay / "proof.inc"
            source = once(proof.read_text(), "inline bool checkQuery(",
                          (HERE / "slot_bound.inc").read_text() + "\ninline bool checkQuery(")
            source = once(source, "  ++planner_counts::frame.queries;", """  ++planner_counts::frame.queries;
  if(key.kind==Query::Split && exceedsSplitSlots(key.target)){
    deferred=false;
    return false;
  }""")
            proof.write_text(source, encoding="utf-8", newline="\n")
        if measure == "journal":
            journal.patch(overlay)
        if measure == "gs":
            film = Path(tmp) / "film"
            portable.call("stage2study/film.py", "prepare", "--overlay", overlay,
                          "--stage1", run.kit, "--out", film)
            overlay = film
        fingerprint = directory_hash(overlay)
        kind = measure if measure in ("gs", "journal") else "extended"
        label = f"{arm}-{kind}-{fingerprint[:16]}"
        stable = overlays / label
        if not stable.exists():
            overlay.rename(stable)
        elif directory_hash(stable) != fingerprint:
            raise ValueError(f"Existing guest overlay changed: {stable}")
    return run.build(label, stable), fingerprint


def main(a):
    if a.work.resolve().is_relative_to(portable.REPO):
        raise ValueError("Choose a work directory outside the clone")
    run = portable.Experiment(a)
    run.prepare()
    if not a.build_only:
        run.emulator()
    for arm in a.arm:
        frozen = run.timing_elf("S2b" if arm == "S2b64" else "final")
        for measure in a.measure:
            if measure == "journal" and arm == "S2b64":
                raise ValueError("S2b64 uses direct assessments and has no journal")
            elf, fingerprint = guest(run, arm, measure)
            if a.build_only:
                print(arm, measure, portable.sha(elf), elf, flush=True)
                continue
            dest = run.w / "pilot5" / arm / measure / f"boot-{a.boot}"
            cases = []
            if measure == "smoke":
                cases = [dict(name="central-smoke", route=0, frames=180)]
            else:
                if measure != "gs":
                    cases.append(dict(name="restart", frames=2400, speed=40, paced=True,
                                      rich=int(measure in ("history", "journal"))))
                cases.append(dict(name="legacy", frames=1210, route=1, film=measure == "gs",
                                  rich=int(measure in ("history", "journal"))))
            identity = dict(arm=arm, measure=measure, overlaySHA256=fingerprint,
                            strippedELF=portable.sha(elf), frozenTimingELF=portable.sha(frozen),
                            inputs=run.manifest["archiveSHA256"], pcsx2=run.manifest["pcsx2"],
                            coldBoot=a.boot, cases=cases)
            manifest = dest / "pilot.json"
            if manifest.exists() and portable.read(manifest) != identity:
                raise ValueError(f"Boot ID already used by a different guest or plan: {dest}")
            portable.write(manifest, identity)
            plan = dest / "plan.json"
            portable.write(plan, cases)
            run.cases(elf, plan, dest)
            for case in cases:
                capture = dest / case["name"]
                receipt = portable.read(capture / "guest/run.json")
                if (receipt["hostfs"] or not receipt["passed"] or not receipt["pine_entry"]["matches_elf"]
                        or receipt["embedded_elf"]["sha256"] != identity["strippedELF"]):
                    raise ValueError(f"Unverified optical capture: {capture}")
                if measure == "gs":
                    portable.call("stage2study/film.py", "decode", "--case", capture,
                                  "--out", capture / "decoded")
                    samples = portable.read(capture / "decoded/legacy.json")
                    if [s["frame"] for s in samples] != [1188]:
                        raise ValueError("Missing or unexpected legacy GS capture")
                elif measure in ("clock", "smoke"):
                    portable.call("stage4/metrics.py", capture, capture / "clock")
                    if measure == "smoke":
                        result = portable.read(capture / "clock/summary.json")
                        if result["frames"] != 180 or result["counters"]["q_realReads"] < 1:
                            raise ValueError("Fresh smoke did not complete its optical read")
                else:
                    portable.call("stage2runtime/audit_stream.py", capture,
                                  portable.EXPERIMENT / "regular/regular_patterns.hpp")
                    if case["name"] == "restart":
                        portable.call("stage4/validation4.py", "progress", portable.EXPERIMENT,
                                      capture, run.pack / "QINDEX.BIN", capture / "restart.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--arm", nargs="+", choices=ARMS, default=CONTROLS)
    parser.add_argument("--measure", nargs="+", choices=("history", "gs", "clock", "journal", "smoke"),
                        default=("history", "gs", "clock"))
    parser.add_argument("--boot", type=int, default=1)
    parser.add_argument("--build-only", action="store_true")
    for name, env in (("cxx", "CXX"), ("ps2dev", "PS2DEV"), ("pcsx2", "TYRAX_PCSX2"),
                      ("ini", "TYRAX_PCSX2_INI"), ("nm", "NM"), ("zstd", "ZSTD_DLL"),
                      ("ee-runtime", "TYRAX_EE_RUNTIME")):
        parser.add_argument("--" + name, type=Path, default=os.environ.get(env))
    main(parser.parse_args())
