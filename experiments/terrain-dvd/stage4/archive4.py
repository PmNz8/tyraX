"""Package the measured Stage 4 results and verify their provenance without booting PCSX2."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import zipfile

from PIL import Image

ARMS = ("S2b", "final")
ROUTES = {"legacy": 9780, "central": 8220, "pace20": 1500, "pace40": 1500}
COMMON = ("inputs", "profile", "pilot", "host", "scaling", "ram", "reproduction", "game")
EVIDENCE = ("timing", "runtime", "quality", "deadlines")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def select(root, portable_bundle):
    paths = [root / n for n in ("report.md", "details.md", "summary.json")]
    groups = [root / n for n in COMMON]
    groups += [root / n / arm for n in EVIDENCE for arm in ARMS]
    groups += [root / "stability" / name for name in (*ARMS, "historical-Q2")]
    for directory in groups:
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        paths.extend(p for p in directory.rglob("*") if p.is_file())
    paths.extend(root / "deadlines" / f"targets-{speed}.csv.gz" for speed in (20, 40))
    paths.append(root / "stability/checkpoint.txt")
    for name in ("README.md", "PORTABLE.md", "lineage.json", "stage4.bundle"):
        paths.append(root / "source" / name)
    members = {p.relative_to(root).as_posix():p for p in paths}
    if portable_bundle:
        members["source/portable.bundle"] = portable_bundle
    return members

def verify_camera_capture(read_bytes, route, proof, seven):
    def read(name):
        return json.loads(read_bytes(name))
    shots = f"GS-captures/strip-GS-{route}"
    frames = read(shots+".json")
    cut = read(f"GS-cuts/{route}/guest-depth.json")
    assert proof["passed"] and not proof["hostfs"] and proof["pine_entry"]["matches_elf"]
    assert proof["payload_sha256"] == cut["sourceTrace"] and proof["image_sha256"] == cut["iso"]
    assert proof["embedded_elf"]["sha256"] == cut["elf"]
    assert len(frames) == len(cut["samples"]) == (5 if route == "central" else 2)
    for capture, draw in zip(frames, cut["samples"]):
        frame = draw["frame"]
        assert frame == capture["frame"] and draw["cut"] == capture["cut"] and draw["drawn"] == capture["draw"]
        assert capture["pose"] == draw["pose"] and capture["rgbSHA256"] == draw["rgbSHA256"]
        with Image.open(io.BytesIO(read_bytes(f"{shots}-{frame}.png"))) as rgb:
            assert rgb.size == (448,448) and digest(rgb.convert("RGB").tobytes()) == draw["rgbSHA256"]
        assert any(v["route"] == route and v["frame"] == frame and v["drawn"] == len(draw["drawn"]) for v in seven)

def validate_receipts(z):
    def read(name):
        return json.loads(z.read(name))
    summary = read("summary.json")
    assert summary["complete"] and summary["matchedBoots"] == dict.fromkeys(ARMS, 12)
    for arm in ARMS:
        pooled = read(f"timing/{arm}/summary.json")["all"]
        assert pooled["postFrames"] == sum(n-1 for n in ROUTES.values()) * 3
        for route, n in ROUTES.items():
            for i in range(1, 4):
                base = f"timing/{arm}/{route}-{i}"
                receipt = read(base+"/receipt.json")
                assert receipt["passed"] and not receipt["hostfs"] and receipt["pine_entry"]["matches_elf"]
                assert receipt["frames"] == n and read(base+"/summary.json")["postFrames"] == n-1
                assert z.getinfo(base+"/frames.csv.gz").file_size > 0
        for prefix in ("quality", "reproduction/quality"):
            camera_root = f"{prefix}/{arm}/"
            seven = read(camera_root+"GS/seven.json")
            assert len(seven)==7
            for route in ("central", "legacy"):
                proof = read(camera_root+f"GS-cuts/{route}/receipt.json")
                verify_camera_capture(lambda name: z.read(camera_root+name), route, proof, seven)
    game = read("game/verification.json")
    iso = z.read("game/Skalna-Dolina-etap4.iso")
    elf = z.read("game/Skalna-Dolina-etap4.elf")
    boot = game["embedded_elf"]
    assert game["passed"] and not game["hostfs"] and game["pineEntry"]["matches_elf"]
    assert digest(iso) == game["copiedDiscSHA256"] == game["independentlyAuthoredDiscSHA256"] == summary["ordinary"]["iso"]
    assert digest(elf) == boot["sha256"] == summary["ordinary"]["elf"]
    start = boot["lba"] * 2048
    assert iso[start:start+boot["size"]] == elf
    assert read("reproduction/clean-checkout.json")["ordinaryIsoMatchesOriginal"]

def verify(path):
    with zipfile.ZipFile(path) as z:
        if bad := z.testzip():
            raise ValueError(f"Bad CRC in {bad}")
        entries = json.loads(z.read("manifest-sha256.json"))["files"]
        names = z.namelist()
        if len(set(names)) != len(names) or set(names) != set(entries) | {"manifest-sha256.json"}:
            raise ValueError("Invalid archive membership")
        for name, info in entries.items():
            data = z.read(name)
            if info["bytes"] != len(data) or info["sha256"] != digest(data):
                raise ValueError(f"File checksum mismatch: {name}")
        validate_receipts(z)
    with path.open("rb") as f:
        print(f"{path.name}  {len(entries)} hashes verified  {path.stat().st_size} bytes  {hashlib.file_digest(f,'sha256').hexdigest()}")

def put(z, name, data):
    info=zipfile.ZipInfo(name, (1980,1,1,0,0,0))
    info.external_attr=0o100644 << 16
    packed = Path(name).suffix in (".gz",".png",".xz",".bundle")
    z.writestr(info, data, compress_type=zipfile.ZIP_STORED if packed else zipfile.ZIP_DEFLATED, compresslevel=None if packed else 8)

def build(root, dest, portable):
    members = select(root,portable)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        target=Path(tmp)/dest.name
        index = {}
        with zipfile.ZipFile(target,"w") as z:
            for name, source in sorted(members.items()):
                data=source.read_bytes()
                if name.endswith((".md",".json",".csv",".txt",".ini")):
                    normalized=re.sub(rb"[/\\]+",b"/",data.lower())
                    if b"c:/users/" in normalized or b"/appdata/local/temp/" in normalized:
                        raise ValueError(f"Machine-local path in public evidence: {name}")
                index[name]={"bytes":len(data),"sha256":digest(data)}
                put(z,name,data)
            put(z,"manifest-sha256.json",(json.dumps({"algorithm":"SHA-256","files":index},indent=2)+"\n").encode())
        verify(target)
        target.replace(dest)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sp=p.add_subparsers(dest="action",required=True)
    create=sp.add_parser("build")
    create.add_argument("root",type=Path)
    create.add_argument("destination",type=Path)
    create.add_argument("--portable-bundle",type=Path)
    check=sp.add_parser("verify")
    check.add_argument("archive",type=Path)
    a=p.parse_args()
    if a.action=="build":
        build(a.root,a.destination,a.portable_bundle)
    else:
        verify(a.archive)
