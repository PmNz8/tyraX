"""Check the frozen inputs and package measured evidence without SDK, BIOS, disc or executables."""
import argparse
import hashlib
from pathlib import Path
import shutil
import zipfile

from compose import HERE, portable
from endframe import timeline
from read6 import MS
from run import CONTROLS, QUIET

BASE = "051d16f961f5b26baf110a2e38e22cdb8da02413"
STAGE5 = "4193b1cb5667c16c3be14383fb7dc5c02d0b1c1d"


def compare(one, two):
    a, b = timeline(one), timeline(two)
    assert len(a) == len(b)
    def pubs(rows):
        return [(r["iteration"],r["q_cutHash"]) for r in rows if r["q_cutHash"]]
    pa, pb = pubs(a), pubs(b)
    keys = "q_generation q_drawHash q_cutHash pageSequence job beneficiary donor".split()
    differences = {}
    for key in keys:
        indexes = [i for i,(l,r) in enumerate(zip(a,b)) if l[key] != r[key]]
        differences[key] = dict(frames=len(indexes), first=indexes[0] if indexes else None)
    mismatch = next(([i,x,y] for i,(x,y) in enumerate(zip(pa,pb)) if x[1] != y[1]), None)
    return dict(publications=[len(pa),len(pb)], firstDifferentOperation=mismatch,
                sameOperationOrder=[p for _,p in pa]==[p for _,p in pb], different=differences)


def summarize(case, evidence):
    work = case.parents[2]
    base = case.parent
    identity = portable.read(base / "identity.json")
    receipt = portable.read(case / "guest/run.json")
    assert receipt["payload_sha256"] == portable.sha(case / "guest/payload.bin")
    assert receipt["image_sha256"] == portable.sha(case / "test.iso")
    assert receipt["embedded_elf"]["sha256"] == identity["elf"]
    assert identity["controlELF"] == CONTROLS[identity["arm"]] and identity["quiet"] == QUIET
    assert receipt["pcsx2_sha256"] == identity["pcsx2"] and receipt["pine_entry"]["matches_elf"]
    assert not receipt["hostfs"] and receipt["physical_drive"] == "unverified" and receipt["passed"]
    assert "--unlimited" in portable.read(case / "invocation.json")
    build = work / identity["build"]
    assert portable.sha(build / "bin/t2m.elf") == identity["elf"]
    evidence.add(build / "manifest.json")
    for folder in work.glob("s6-library-*"):
        manifest = folder / "library.json"
        if manifest.is_file() and portable.read(manifest)["sha256"] == identity["linked"]:
            assert portable.sha(folder / "libtyra.a") == identity["linked"]
            evidence.add(manifest)
    for name in ("identity.json", "plan.json"):
        evidence.add(base / name)
    for name in ("QTEST.CFG", "STAGE2.CFG", "invocation.json", "guest/run.json", "guest/payload.bin"):
        evidence.add(case / name)
    for folder in ("decoded","spatial","stream/derived"):
        evidence.update(p for p in (case/folder).glob("*") if p.is_file())
    decoded = case / "decoded"
    times = portable.read(decoded / "timing.json")
    startup = portable.read(decoded / "startup.json")
    h = startup["header"]
    slots = startup["slots"]
    assert h["events"] == 22 and [s["id"] for s in slots if s["published"]] == [1,2,3,4]
    assert [s["generation"] for s in slots if s["state"]==3] == [1,2,3,4,5]
    assert h["activePage"] == 0xffffffff and h["tag0"] == 0 and h["tag1"] == 0xffffffff
    rows = timeline(case)
    out = dict(identity=identity, iso=receipt["image_sha256"], payload=receipt["payload_sha256"],
               mailbox=receipt["mailbox_words"], timings=times, sceneMs=h["initTicks"]/MS,
               terrainInitMs=h["bootTicks"]/MS, loopWorkMs=sum(r["work"] for r in rows[1:])/MS,
               overAdmission=sum(bool(r["q_overGeom"]) for r in rows), reads=rows[-1]["pageSequence"],
               ledgerBytes=h["extraBytes"], qdrBytes=h["traceBytes"], turnDraw=rows[h["turn"]]["q_drawHash"])
    if (decoded / "depth.json").exists():
        depth = portable.read(decoded / "depth.json")
        assert depth["payload"] == out["payload"] and depth["disc"] == out["iso"]
        progress = portable.read(case / "spatial/progress.json")
        out["depth"] = depth
        out["progress"] = {k:v for k,v in progress.items() if k not in ("publications","focus")}
        out["progress"]["linked"] = [[r["f"],r["linked"]] for r in progress["publications"] if r["linked"]]
    if (decoded / "components.json").exists():
        profile = portable.read(decoded / "components.json")
        out["renderer"] = {k:v for k,v in profile.items() if k!="window"}
    return out


def main(work, fresh, dest):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError(f"Choose an empty publication directory: {dest}")
    dest.mkdir(exist_ok=True, parents=True)
    kit = portable.read(portable.FIXTURES / "inputs.json")
    assert len(kit["files"]) == 137
    roots = {"primary":work,"fresh":fresh}
    cases, files = {}, {}
    labels = [f"A1-{step}-{a}-legacy-quiet-1" for step in (2,3) for a in CONTROLS]
    labels += [f"A2-1-{a}-legacy-quiet-1" for a in ("S4","S5")]
    labels += [f"B1-3-S5-{r}-{p}-1" for r in ("legacy","restart") for p in ("quiet","probe")]
    labels += [f"B2-3-S5-{r}-probe-1" for r in ("legacy","restart")]
    labels += ["B1-3-S5-legacy-light-1"]
    key = "B1-3-S5-legacy-probe-1"
    for prefix, root in roots.items():
        portable.verify_inputs(root / "inputs", kit["files"])
        evidence = {root / "prepared.json"}
        for label in labels if prefix=="primary" else [key]:
            route = "restart" if "-restart-" in label else "legacy"
            case = root / "runs" / label / route
            cases[label if prefix=="primary" else "fresh"] = summarize(case, evidence)
        for arm in CONTROLS if prefix=="primary" else ["S5"]:
            path, = root.glob(f"build-{arm}-extended-*/manifest.json")
            assert portable.read(path)["elf_sha256"] == CONTROLS[arm]
            evidence.add(path)
        evidence.update(root.glob("targets-*.csv.gz"))
        for path in evidence:
            files[prefix+"/"+path.relative_to(root).as_posix()] = path

    a = {name:value for name,value in cases.items() if name.startswith("A")}
    assert len({r["timings"]["cameraSHA256"] for r in a.values()}) == 1
    assert len({r["progress"]["targetSHA256"] for r in a.values()}) == 1
    check = {}
    for step, offset in ((2,27),(3,42)):
        runs = [r["timings"] for k,r in a.items() if k.startswith(f"A1-{step}")]
        starts = [r["capture"]["readStart"] for r in runs]
        ends = [r["capture"]["readEnd"] for r in runs]
        error = max(r["timeMs"]["late"]["max"] for r in runs)
        trigger = max(abs(v-offset) for v in starts)
        passed = (error<=.1 and trigger<=.1 and max(ends)-min(ends)<=.5 and
                  all(r["poses"]==1210 and r["capture"]["withinNext"] and r["capture"]["pose"]==1188 for r in runs))
        check[step] = dict(maxPoseErrorMs=error,maxTriggerErrorMs=trigger,completionSpreadMs=max(ends)-min(ends),
                           strict=passed)
    assert check[3]["strict"]
    freshMatch = dict(elf=cases["fresh"]["identity"]["elf"]==cases[key]["identity"]["elf"],
                      library=cases["fresh"]["identity"]["linked"]==cases[key]["identity"]["linked"],
                      iso=cases["fresh"]["iso"]==cases[key]["iso"],
                      turnDraw=cases["fresh"]["turnDraw"]==cases[key]["turnDraw"],
                      builds=cases["fresh"]["renderer"]["turn"]["bakedBuilds"]==cases[key]["renderer"]["turn"]["bakedBuilds"])
    assert all(freshMatch.values())
    def case(label):
        return work / "runs" / label / ("restart" if "-restart-" in label else "legacy")
    diffs = {}
    for label, other in [("A1-3-S2b64-legacy-quiet-1","A1-3-S5-legacy-quiet-1"),
                         ("A1-3-S4-legacy-quiet-1","A1-3-S5-legacy-quiet-1"),
                         ("B1-3-S5-legacy-light-1",key),("B1-3-S5-legacy-quiet-1",key),
                         ("B1-3-S5-restart-quiet-1","B1-3-S5-restart-probe-1")]:
        diffs[label+" / "+other] = compare(case(label), case(other))
    result = dict(publication=BASE,runner=STAGE5,inputs=kit["archiveSHA256"],inputCount=137,
                  controls=CONTROLS,quiet=QUIET,A1=check,history=diffs,cleanReproduction=freshMatch,boots=cases)
    portable.write(dest / "summary.json", result)
    for arm in CONTROLS:
        src = case(f"A1-3-{arm}-legacy-quiet-1") / "decoded"
        for name, file in (("gs","legacy-1188.png"),("depth","depth.png")):
            shutil.copyfile(src/file, dest / f"{arm}-{name}.png")
    with zipfile.ZipFile(dest / "measurements.zip","w",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        hashes = []
        for name, path in sorted(files.items()):
            hashes.append(portable.sha(path)+"  "+name+"\n")
            z.write(path,name)
        z.writestr("SHA256SUMS","".join(hashes))
    with zipfile.ZipFile(dest / "measurements.zip") as z:
        assert set(z.namelist()) == set(files) | {"SHA256SUMS"}
        for row in z.read("SHA256SUMS").decode().splitlines():
            sha, name = row.split("  ",1)
            assert hashlib.sha256(z.read(name)).hexdigest() == sha
    with (dest / "SHA256SUMS").open("w",newline="\n") as out:
        for path in sorted(dest.iterdir()):
            if path.name!="SHA256SUMS":
                out.write(portable.sha(path)+"  "+path.name+"\n")
    print(len(cases), "verified boots,",len(files),"files",check,freshMatch)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("work","fresh","dest"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    main(a.work.resolve(), a.fresh.resolve(), a.dest.resolve())
