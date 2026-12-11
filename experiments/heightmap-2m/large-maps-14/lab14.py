"""Use the stage 13 optical runner, trace codec, observer and verified private inputs."""
import os
from pathlib import Path
import shutil
import sys

D = Path(__file__).resolve().parent
PREV = D.parent / "large-maps-13"
sys.path.insert(0, str(PREV))
import lab13 as base
from lab13 import WORK, RESULTS, MS, GAME, NONE, lab12, load, save, digest, read, np

CASES = {"sideband": (50, 900), "cornerband": (51, 900),
         "approach": (52, 1500), "turncut": (53, 1300)}
EXTRA_CASES = {"interiorband": (54, 1000)}

def config(label, witness=False):
    first, *opts = label.split("_")
    name = first.split("-")[0]
    if name not in CASES and name not in EXTRA_CASES:
        return base.configuration(label, witness)
    route, steps = (CASES | EXTRA_CASES)[name]
    policy, chase, parts, *photo = opts
    return " ".join(map(str, (route, 7168, 1, steps, 0, 71 if witness else 0,
                              chase, parts, policy, photo[0] if photo else 0)))

base.old.cfg = config
launch = lab12.launch

def pin():
    sources = load(PREV / "results/SOURCES.json")
    old_work = Path(os.environ["H2ROOT"]) / "Etap13/praca"
    builds = {"A13":"B13", "terrainA":"terrainTimeB", "minimalA":"play",
              "terrainMinA":"terrainMinB", "witnessA":"proof", "eastReturnA":"eastReturnB"}
    checked = {}
    for arm, original in builds.items():
        rec = sources["builds"][original]
        dest = WORK / "builds" / arm
        dest.mkdir(parents=True, exist_ok=True)
        for file, key in (("H6.elf","elf"),("build.json","receipt"),("map.json","layout")):
            if not (dest / file).exists():
                shutil.copyfile(old_work / "builds" / original / file, dest / file)
            assert digest(dest / file) == rec[key], (arm, file)
        checked[arm] = {k:rec[k] for k in ("commit","elf","receipt","layout","input")}
    assets = load(PREV / "results/pin13.json")
    src, media = (Path(os.environ[k]) for k in ("H2SRC","H9_MEDIA"))
    for name,file in (("master",src/"gen/H2-32768.f32"),("pages",src/"pages64.bin"),
                      ("anchor170",media/"anchor170.f32"),("scene",media/"scene.bin")):
        assert digest(file) == assets[name]["sha256"]
        checked[name] = dict(path=str(file), bytes=file.stat().st_size, sha256=assets[name]["sha256"])
    disc = Path(os.environ["H2ISO"])
    assert digest(disc) == "11a7748584692b219457e87f3b2a434dc50384b3570b7f87fef55d84c5eb707a"
    checked["disc"] = load(disc.with_suffix(".json"))
    save(RESULTS / "pin14.json", checked)
    print("Pinned", len(builds), "ELFs, media, master and standalone B13 disc.", flush=True)

if __name__ == "__main__":
    for job in sys.argv[1:]:
        if job == "pin": pin()
        else: launch(*job.split(":"))

