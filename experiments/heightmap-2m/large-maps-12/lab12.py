"""Stage 12 serial runner for the pinned optical release and measured variants."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

D = Path(__file__).resolve().parent
PREV = D.parent / "large-maps-11"
ROOT = Path(os.environ.get("H2ROOT") or (D.parents[3] if len(D.parents)>3 else D.parent))
WORK = Path(os.environ.get("H2WORK", ROOT / "LargeMap-12"))
RESULTS = Path(os.environ.get("H9_RESULTS", WORK / "results"))
DVD = Path(os.environ.get("H2ISO", ROOT / "TyraX_H2_duze_mapy_etap11_DVD.iso"))
defaults = {"H2ROOT": ROOT, "H2WORK": WORK, "H2SRC": ROOT / "LargeMap-1",
    "H2HOST": ROOT / "LargeMap-8/host", "H9_MEDIA": ROOT / "LargeMap-11/fresh11-final/media",
    "H9_RESULTS": RESULTS, "H2ISO": DVD, "PS2DEV": Path(os.environ["LOCALAPPDATA"]) / "tyra-editor/toolchain/ps2dev",
    "TYRAX_EE_RUNTIME": ROOT / "tyraX/.tyrax-tools/msys64/mingw32/bin",
    "TYRAX_PCSX2": ROOT / ".tyrax-tools/PCSX2/pcsx2-qt.exe",
    "TYRAX_PCSX2_INI": ROOT / ".tyrax-tools/PCSX2/inis/PCSX2.ini"}
for key, value in defaults.items():
    os.environ.setdefault(key, str(value))
os.environ.setdefault("PS2SDK", str(Path(os.environ["PS2DEV"]) / "ps2sdk"))
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["PATH"] = str(ROOT / ".tyrax-tools/mingw64/bin") + os.pathsep + os.environ["PATH"]
sys.path[:0] = [str(PREV), str(D.parent/"large-maps-10"), str(Path(os.environ["H2SRC"])/"py")]
import lab11 as lab
from lab11 import old, read, load, save, NONE, MS, GAME, summary

def configuration(label, witness=False):
    head,policy,chase,parts,*camera = label.split("_")
    key = head.split("-")[0]
    routes = {"slope":24, "ridge":25, "border":26}
    if key in routes:
        return " ".join(map(str,[routes[key],7168,1,1000,0,23 if witness else 0,
                                 chase,parts,policy,camera[0] if camera else 0]))
    if key in ("journey","keyboard","revisit","shortreturn"):
        route,n,prep={"journey":(18,11800,180),"keyboard":(27,1280,0),"revisit":(28,1140,0),
                      "shortreturn":(27,5400,0)}[key]
        return " ".join(map(str,[route,7168,1,n,prep,23 if witness else 0,chase,parts,policy,0]))
    return lab.config(label,witness)
old.cfg = configuration

REPORT_REV = "c95e1a49d391124d2bd35ef42e5ddcb409e68b78"
BASE_REV = "7f2676f162f95b85bea79fa6aa50b3640707a5b3"
def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def pin():
    manifest = load(PREV/"results/SOURCES.json")
    previous = load(PREV/"results/pin.json")
    inputs = {"master": (Path(os.environ["H2SRC"])/"gen/H2-32768.f32", previous["master"]),
        "pages": (Path(os.environ["H2SRC"])/"pages64.bin", previous["pages"]),
        "scene": (Path(os.environ["H9_MEDIA"])/"scene.bin", previous["scene"]),
        "anchor170": (Path(os.environ["H9_MEDIA"])/"anchor170.f32", manifest["builds"]["play"]["anchors"]),
        "disc": (DVD, "127fd1cadff1862c4badfd72db2a1e622c20f44337284f8244961ea0446607ae"),
        "kit": (ROOT/"TyraX_H2_duze_mapy_etap11_ANALIZA.zip", "fad12f262e62fee9e46e34c2a998c5049110b6e9af530ec5e1f717db433a3782")}
    for label, (path, expected) in inputs.items():
        assert digest(path) == expected, label
    controls = {"A": "live", "release11": "play", "witness11": "proof", "terrain11": "terrain"}
    for arm, name in controls.items():
        dst = WORK/"builds"/arm
        dst.mkdir(parents=True, exist_ok=True)
        receipt = manifest["builds"][name]
        assert receipt["commit"] == BASE_REV
        for file, key in [("H6.elf","elf"),("build.json","receipt"),("map.json","layout")]:
            source = ROOT/"LargeMap-11/builds"/name/file
            assert digest(source) == receipt[key]
            if not (dst/file).exists():
                shutil.copyfile(source, dst/file)
            assert digest(dst/file) == receipt[key]
        lab.keep(arm)
    save(RESULTS/"pin.json", {label: {"file": path.name, "sha256": expected, "size": path.stat().st_size}
        for label,(path,expected) in inputs.items()} | {"base": BASE_REV, "backup": REPORT_REV})
    print("Verified original height grid, pages, scene, anchors, DVD, kit and four control builds.", flush=True)

def launch(arm, *labels):
    # Reuse the pinned private PCSX2 harness. Check the physical image once per invocation.
    # Each launch hashes its ELF, BIOS, emulator and profile, then closes before reduction.
    info = load(WORK/"builds"/arm/"build.json")
    image = old.MEDIA
    expected = load(image.with_suffix(".json"))
    assert checked(image) == expected["sha256"]
    assert checked(WORK/"builds"/arm/"H6.elf") == info["elf"]
    lab.keep(arm)
    for label in labels:
        folder = RESULTS/arm/label
        scratch = WORK/"runs"/arm/label
        config = "disc" if label == "disc" else old.cfg(label, info["validation"])
        if label == "disc":
            assert expected["files"]["TYRAX.ELF"]["sha256"] == info["elf"]
        if not (folder/"run.json").exists():
            if not (scratch/"run.json").exists():
                if info.get("fence",0)>=2 or label.startswith(("keyboard","shortreturn")):
                    import host12
                    host12.run(WORK/"builds"/arm/"H6.elf",scratch,image,config,
                               single="nomtvu" in label,keyboard=label.startswith(("keyboard","shortreturn")),
                               shortreturn=label.startswith("shortreturn"))
                else:
                    old.run(WORK/"builds"/arm/"H6.elf", scratch, image, config,
                            timeout=560 if label.startswith("long") else 210)
            else:
                assert (scratch/"elf/H6.done").exists() or (label=="disc" and "H6 play frame=900 " in (scratch/"emulog.txt").read_text(errors="replace")), ("incomplete",scratch)
            old.collect(scratch,folder)
            shutil.copyfile(scratch/"host.json",folder/"host.json")
            if info.get("fence"):
                shutil.copyfile(scratch/"elf/H12.fence", folder/"H12.fence")
            if (scratch/"threads.json.gz").exists():
                shutil.copyfile(scratch/"threads.json.gz",folder/"threads.json.gz")
        record = load(folder/"run.json")
        assert record["elf"] == info["elf"] and record["disc"] == expected["sha256"] and record["config"] == config
        reference = load(PREV/"results/live/speed40-1_10_1_3/run.json")
        if "nomtvu" in label:
            assert record["speed"]==dict(reference["speed"],vuThread="false")
            assert record["profile"]==digest(WORK/"profiles/single-vu/benchmark-profile.ini")
        for key in (["bios","application","gs","cpu"] if "nomtvu" in label else ["bios","application","profile","gs","cpu","speed"]):
            assert record[key] == reference[key], (key,arm,label)
        print("OK",arm,label,flush=True)

from functools import lru_cache
checked = lru_cache(maxsize=32)(digest)

if __name__ == "__main__":
    for job in sys.argv[1:]:
        if job == "pin": pin()
        elif job == "preflight":
            launch("release11","disc")
            launch("A","speed40-check_10_1_3","blind-check_10_1_3")
        else: launch(*job.split(":"))
