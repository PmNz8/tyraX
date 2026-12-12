"""Recover the stage 15 release using the PR snapshot and authenticated external inputs."""
from pathlib import Path
import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
HEAD15 = "befd4d45560ebbf0e5ffb9e7b4daafd3409279b9"
MEASURED15 = "6ae84a1b076f968878f043728c4ff8d357ac4533"
ARCHIVE = "121f88f5e48a55b1b80dbc9fa3b53a280619d11d39b9947f633426be2293d80e"
WORK = Path(os.environ["H2WORK"]).resolve()
BASE = WORK.parent
KIT = BASE / "kit"
PR = BASE / "pr23"
H2 = "experiments/heightmap-2m/large-maps-15"
PROGRAMS = ("minB", "B15")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def git(*args):
    return subprocess.check_output(["git", "-c", "core.autocrlf=false", *args], cwd=HERE.parents[2])


def unpack():
    assert not WORK.exists() and not PR.exists() and not KIT.exists()
    assert Path(os.environ["H2ISO"]).resolve() == WORK / "candidate.iso"
    git("merge-base", "--is-ancestor", MEASURED15, HEAD15)
    snapshot = git("archive", "--format=zip", HEAD15, "--", H2)
    with zipfile.ZipFile(io.BytesIO(snapshot)) as z:
        z.extractall(PR)
    public = PR / H2 / "results"
    index = read(public / "SOURCES.json")
    assert index["selected"] == "minB" and index["diagnostic"] == "B15"
    assert digest(public / "source.zip") == index["archive"]
    pin = read(public / "pin15.json")
    archive = Path(os.environ["H2ROOT"]) / "Etap15/TyraX_H2_duze_mapy_etap15_ANALIZA.zip"
    assert digest(archive) == ARCHIVE
    with zipfile.ZipFile(archive) as outer:
        inner = outer.read("odtworzenie.zip")
    kit_sha = hashlib.sha256(inner).hexdigest()
    assert kit_sha == read(public / "rebuild15.json")["kit"]
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        items = json.loads(z.read("PACKAGE.json"))["files"]
        assert set(z.namelist()) == set(items) | {"PACKAGE.json"}
        for name, expected in items.items():
            dest = (KIT / name).resolve()
            assert dest.is_relative_to(KIT) and not dest.exists()
            data = z.read(name)
            assert hashlib.sha256(data).hexdigest() == expected
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        (KIT / "PACKAGE.json").write_bytes(z.read("PACKAGE.json"))
    for name in PROGRAMS:
        b = index["builds"][name]
        assert b["commit"] == MEASURED15
        inner_index = read(KIT / "large-maps-15/results/SOURCES.json")
        assert inner_index["builds"][name] == b
    for name, data in pin["assets"].items():
        src = Path(data["path"])
        assert src.stat().st_size == data["bytes"] and digest(src) == data["sha256"], name
        if name in ("scene", "anchor170"):
            assert digest(KIT / "media" / src.name) == data["sha256"]
    assert Path(os.environ["H2HOST"]).resolve() == KIT / "host"
    assert Path(os.environ["H9_MEDIA"]).resolve() == KIT / "media"
    manifest = dict(pr=HEAD15, measured=MEASURED15, source=index["archive"], archive=ARCHIVE,
                    kit=kit_sha, verifiedKitFiles=len(items), assets=pin["assets"], profile=pin["profile"])
    save(BASE / "inputs.json", manifest)
    print("Verified PR #23, runtime kit, original map, scene and anchor data", flush=True)


def rebuild():
    public = PR / H2 / "results"
    index = read(public / "SOURCES.json")
    receipt = read(BASE / "inputs.json")
    for arm in PROGRAMS:
        dest = WORK / "builds" / arm
        if not (dest / "rebuilt.json").exists():
            subprocess.run([sys.executable, "-B", "../large-maps-12/restore12.py", arm,
                            dest, "--source", public], cwd=KIT / "large-maps-15", check=True)
        assert digest(dest / "H6.elf") == index["builds"][arm]["elf"]
        assert read(dest / "rebuilt.json")["sourceCommit"] == MEASURED15
        receipt[arm] = digest(dest / "H6.elf")
    image = WORK / "candidate.iso"
    if not image.exists():
        subprocess.run([sys.executable, "-B", "../large-maps-6/disc6.py", os.environ["H2SRC"],
                        WORK / "writer", WORK / "builds/minB/H6.elf", image], cwd=KIT / "large-maps-15", check=True)
    assert read(image.with_suffix(".json")) == index["disc"]
    assert digest(image) == index["disc"]["sha256"]
    receipt["disc"] = index["disc"]
    save(BASE / "reproduction.json", receipt)
    print("PLAY, timing ELF and entire ISO match", flush=True)


if __name__ == "__main__":
    for job in sys.argv[1:]:
        {"unpack": unpack, "build": rebuild}[job]()
