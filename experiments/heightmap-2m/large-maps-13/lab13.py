"""Run one optical emulator at a time and decode lossless boundary cut records."""
import gzip
import json
import os
from pathlib import Path
import struct
import sys

D = Path(__file__).resolve().parent
BASE = D.parent / "large-maps-12"
sys.path.insert(0, str(BASE))
import lab12
import lab10
from lab12 import WORK, RESULTS, MS, GAME, NONE, read, load, save, digest, old, lab
from trace6 import np

spec = load(D / "routes.json")
sites = spec["sides"] + spec["corners"] + spec["reserve"]
original_cfg = lab12.configuration

def configuration(label, witness=False):
    first, *options = label.split("_")
    name = first.split("-")[0]
    if name not in {site["name"] for site in sites}:
        return original_cfg(label, witness)
    index = next(i for i, site in enumerate(sites) if site["name"] == name)
    speed = int(first.split("-")[1])
    corner = index in (4,5,6,7,9)
    frames = spec["timeoutUpdates"][("corner" if corner else "side") + str(speed)]
    policy, chase, parts, *photo = options
    return " ".join(map(str, (30 + index*2 + (speed == 40), 7168, 1, frames,
        0, 211 if witness else 0, chase, parts, policy, photo[0] if photo else 0)))

old.cfg = configuration
original_blob = lab10.blob

def unpack_cuts(folder, kind):
    data = original_blob(folder, kind)
    if kind != "bin":
        return data
    meta, pos = lab10.unpack(lab10.META, data)
    if meta["route"] < 30 or pos == len(data):
        return data
    # All scalar, timing and queue fields have the unchanged stage 12 layout.
    scalar_bytes = 4*(len(lab10.ROW.split()) + len(lab10.EVENT.split()) + 3 +
        len(lab10.FIELDS.split()) + len(lab10.SHOT.split()) + len(lab10.FS.split())) + 8*(len(lab10.POSE.split()) + len(lab10.DS.split()))
    row = lab10.ROW.split()
    q_offset = 4*len(row) + 8*len(lab10.POSE.split())
    output = bytearray(data[:pos])
    previous = [None, None]
    for _ in range(meta["frames"] + meta["prepare"]):
        start = pos
        queued, = struct.unpack_from("<I", data, start + q_offset)
        output.extend(data[start:start+scalar_bytes])
        pos += scalar_bytes
        flags, = struct.unpack_from("<I", data, pos)
        pos += 4
        for n, field in enumerate(("n", "count")):
            count, = struct.unpack_from("<I", data, start + 4*row.index(field))
            if flags & (1 << n):
                marks = np.frombuffer(data, "<u4", count=count, offset=pos)
                pos += 4*count
                expanded = np.empty((count,2), "<u4")
                expanded[:,0] = (marks >> 27 << 24) | (((marks >> 16) & 2047) << 12) | ((marks >> 5) & 2047)
                expanded[:,1] = marks & 31
                previous[n] = expanded.tobytes()
            assert previous[n] is not None and len(previous[n]) == count*8
            output.extend(previous[n])
        output.extend(data[pos:pos+4*queued])
        pos += 4*queued
    assert pos == len(data)
    return bytes(output)

lab10.blob = unpack_cuts

def pin():
    manifest = load(BASE / "results/SOURCES.json")
    reference = load(BASE / "results/pin.json")
    checks = {}
    for key, path in (("master",Path(os.environ["H2SRC"])/"gen/H2-32768.f32"),
            ("pages",Path(os.environ["H2SRC"])/"pages64.bin"),("scene",Path(os.environ["H9_MEDIA"])/"scene.bin"),
            ("anchor170",Path(os.environ["H9_MEDIA"])/"anchor170.f32")):
        checks[key] = {"sha256":digest(path),"bytes":path.stat().st_size}
        assert checks[key]["sha256"] == reference[key]["sha256"]
    for arm, prior in {"A12":"B","play12":"play","proofA12":"proof","terrainA12":"terrain12"}.items():
        b = manifest["builds"][prior]
        for name, key in (("H6.elf","elf"),("build.json","receipt"),("map.json","layout")):
            assert digest(WORK/"builds"/arm/name) == b[key]
        checks[arm] = {"elf":b["elf"], "commit":b["commit"]}
    save(RESULTS / "pin13.json", checks)

if __name__ == "__main__":
    for job in sys.argv[1:]:
        if job == "pin":
            pin()
        else:
            lab12.launch(*job.split(":"))

