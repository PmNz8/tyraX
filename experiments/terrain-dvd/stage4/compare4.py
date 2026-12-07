"""Verify workload identities and compare a fresh portable run with the recorded measurements."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import subprocess

from archive4 import verify_camera_capture
from aggregate4 import ROUTES, read, save, sha


def require(condition, message):
    if not condition:
        raise ValueError(message)


def optical(path):
    r = read(path)
    require(r["passed"] and not r["hostfs"] and r["pine_entry"]["matches_elf"], f"Incomplete optical proof in {path}")
    return {k:r[k] for k in ("image_sha256", "embedded_elf", "pcsx2_sha256", "payloads", "pine_entry", "hostfs", "passed")}


def same_disc(a, b, label):
    for k in ("image_sha256", "embedded_elf", "pcsx2_sha256", "payloads"):
        require(a[k] == b[k], f"{label} differs in {k}")


def compare(reference, fresh, checkout, out, save_series=False):
    results = fresh / "results"
    out.mkdir(exist_ok=True, parents=True)
    data = {"scope":"New Git working tree and isolated scratch. Optical observations may vary between boots.",
            "implementationCommit":subprocess.check_output(["git","-C", str(checkout),"rev-parse","HEAD"],text=True).strip()}
    inputs = checkout / "experiments/terrain-dvd/stage4/fixtures"
    manifest = read(inputs/"inputs.json")
    data["fixtureDigest"] = sha(inputs/manifest["archive"])
    require(data["fixtureDigest"] == manifest["archiveSHA256"], "Unexpected fixture archive")
    for label, item in manifest["files"].items():
        require(sha(fresh/"inputs"/label) == item["sha256"], f"Different frozen input: {label}")
    data["verifiedFixtureMembers"] = len(manifest["files"])
    builds = {}
    for name in ("protected-S2b", "protected-S3b", "profile-S3b", "S2b", "final", "film-S2b", "film-final", "ram-final"):
        p=fresh/("build-"+name)
        builds[name]=sha(p/"bin/t2m.elf")
        require(builds[name] == read(p/"manifest.json")["elf_sha256"], f"{name} build receipt")
    require(all(builds["protected-"+arm] == val for arm,val in manifest["protectedBuilds"].items()),"Control executable mismatch")
    require(builds["profile-S3b"] == read(reference/"profile/S3b/legacy/profile-runs.json")["receipt"]["embedded_elf"]["sha256"],"Profile ELF mismatch")
    data["guestBuilds"] = builds
    data["sameFinalHostHistories"] = read(fresh/"host/final/host.json") == read(reference/"host/fixtures.json")
    data["sameCompletedHostDecisions"] = read(fresh/"audit-final/audit.json") == read(reference/"host/cold-equivalence.json")
    require(data["sameFinalHostHistories"] and data["sameCompletedHostDecisions"],"Restored host admission differs")
    data["q2HostCheckpoint"] = read(fresh/"host/Q2/host.json")
    q2 = data["q2HostCheckpoint"]["0"]
    require(q2["last120Distinct"] == 2 and q2["last120Changes"] == 119,"Missing Q2 witness")
    data["q2Optical"] = optical(fresh/"q2/q2-pace40/guest/run.json")

    smoke = fresh/"smoke/central-smoke/guest"
    with gzip.open(smoke/"frames.csv.gz","rt") as f:
        rows = list(csv.DictReader(f))
    reads=sum(int(r["q_realReads"]) for r in rows)
    data["smoke"]={"frames":len(rows),"guestDvdReadRequests":reads,"receipt":optical(smoke/"run.json")}
    require(len(rows) == 180 and reads > 0, "Invalid optical smoke")
    data["clocks"],data["cameras"],data["progress"] = {},{},{}
    for arm in ("S2b","final"):
        raw = results/"timing"/arm
        for route,n in ROUTES.items():
            for repeat in range(1,4):
                name=f"{route}-{repeat}"
                expected=read(reference/"timing"/arm/name/"receipt.json")
                measured=read(raw/name/"receipt.json")
                same_disc(expected,measured,name)
                require(measured["frames"]==n and measured["stage2"]==expected["stage2"] and measured["qtest"]==expected["qtest"],name)
        timing = read(raw/"summary.json")
        data["clocks"][arm] = {r:{"frames":s["postFrames"],"plannerMs":s["ms"]["planner"],"workMs":s["ms"]["work"]} for r,s in timing.items()}
        if save_series:
            shutil.copytree(raw, out/"timing"/arm, dirs_exist_ok=True)

        gs = results/"quality"/arm/"GS/seven.json"
        cams = read(gs)
        for tag in ("central","legacy"):
            f = optical(fresh/"film"/arm/("strip-GS-"+tag)/"guest/run.json")
            same_disc(f,read(reference/"quality"/arm/"GS-cuts"/tag/"receipt.json"),arm+" GS "+tag)
            f["payload_sha256"] = sha(fresh/"film"/arm/("strip-GS-"+tag)/"guest/payload.bin")
            camera_root = results/"quality"/arm
            verify_camera_capture(lambda name: (camera_root/name).read_bytes(), tag, f, cams)
            if save_series:
                save(out/"quality"/arm/"GS-cuts"/tag/"receipt.json", f)
        require(len(cams) == 7, "Missing optical cameras")
        data["cameras"][arm]=[{k:v[k] for k in ("route","frame","nearP95","nearMissing","nativeOnlyBeyondBothEdges2px","drawn","triangles")} for v in cams]
        data["progress"][arm] = {"hold":read(results/"stability"/arm/"hold.json"), "paced":{}}
        for speed in ("20","40"):
            folder = results/"deadlines"/arm/speed
            deadlines = read(folder/"deadlines.json")
            elapsed = read(folder/"elapsed.json")
            data["progress"][arm]["paced"][speed] = {"onTime":deadlines["within30"],"persistent":deadlines["held30"],
                                                     "windowMs":elapsed["windowMs"]}
        for tag in ("stop-resume","rich-legacy","rich-central","rich-pace20","rich-pace40"):
            same_disc(optical(fresh/"runs"/arm/tag/"guest/run.json"),read(reference/"runtime"/arm/tag/"receipt.json"),arm+" "+tag)
        if save_series:
            for name in ("GS","GS-cuts","GS-captures"):
                shutil.copytree(results/"quality"/arm/name,out/"quality"/arm/name,dirs_exist_ok=True)

    pairs = zip(data["cameras"]["S2b"], data["cameras"]["final"], strict=True)
    data["regressedGsCameras"] = []
    data["absoluteGsCamerasPassing"] = []
    for control, candidate in pairs:
        camera = (candidate["route"], candidate["frame"])
        require(camera == (control["route"],control["frame"]), "Mismatched control and final camera")
        key = f"{camera[0]} f{camera[1]}"
        if (candidate["nearP95"] > control["nearP95"] + 1e-6 or
                candidate["nearMissing"] > control["nearMissing"]):
            data["regressedGsCameras"].append(key)
        if candidate["nearP95"] <= 0.1 and candidate["nearMissing"] == candidate["nativeOnlyBeyondBothEdges2px"] == 0:
            data["absoluteGsCamerasPassing"].append(key)
    for name in ("long-strip","long-zero"):
        same_disc(optical(fresh/"ram/final/runs"/name/"guest/run.json"),read(reference/"ram/final"/(name+"-receipt.json")),name)
    ram=read(fresh/"ram/final/ledger/high-water.json")
    require(ram["frames"]==29460 and len(ram["cycleEnds"])==7,"Incomplete RAM pair")
    data["ram"]={"anchors":ram["samples"],"peakBytes":ram["peak"]["charged"],"lastBytes":ram["last"]["charged"],
                 "anonymousAllowance":ram["anonymous"]["extraAllowanceBytes"]}
    data["restart"] = read(results/"pilot/restart-480.json")
    data["fault"] = read(results/"pilot/fault-recovery.json")
    data["ordinaryGame"] = optical(fresh/"game/final/guest/run.json")
    disc=results/"game/final/Skalna-Dolina-etap4.iso"
    data["ordinaryIsoMatchesOriginal"] = sha(disc)==sha(reference/"game/Skalna-Dolina-etap4.iso")
    require(data["ordinaryIsoMatchesOriginal"],"Ordinary ISO differs between builds")
    require(sha(disc.with_suffix(".elf"))==sha(reference/"game/Skalna-Dolina-etap4.elf"),"Ordinary ELF differs between builds")
    save(out/"clean-checkout.json",data)
    print(f"Compared 24 complete cold boots, 14 GS views, paired RAM, checkpoints and the ordinary disc at {data['implementationCommit']}")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference",type=Path,required=True,help="Extracted reference measurements")
    p.add_argument("--work",type=Path,required=True,help="Scratch directory of a completed portable all run")
    p.add_argument("--checkout",type=Path,default=Path(__file__).resolve().parents[3])
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--save-series",action="store_true",help="Include the fresh integer timing and original GS observations in the output")
    args=p.parse_args()
    compare(args.reference,args.work,args.checkout,args.out,args.save_series)
