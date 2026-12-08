"""Reconstruct the native A and GS-submitted surfaces at one actual pilot camera."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
from PIL import Image

DVD = Path(__file__).resolve().parents[1] / "terrain-dvd"
sys.path[:0] = [str(DVD / "stage3"), str(DVD / "regular")]
from compare import cases
from patterns import topology
from raster_oracle import image, metrics
from sky_dome import depth as sky_depth, visible_ground
from validate import Package


def measure(work, capture):
    kit = work / "inputs/kit"
    sys.path[:0] = [str(kit / "offline/scripts"), str(kit / "visual")]
    from compare_cameras import Depth, view
    from coverage import inner

    shot, = json.loads((capture / "decoded/legacy.json").read_text())
    frame = shot["frame"]
    assert frame == 1188
    pixels = Image.open(capture / f"decoded/legacy-{frame}.png").convert("RGB")
    assert pixels.size == (448, 448)
    assert hashlib.sha256(pixels.tobytes()).hexdigest() == shot["rgbSHA256"]
    heights = np.fromfile(kit / "reference_native/game/measured/t2m.elf", offset=3472824,
                          count=513**2, dtype="<f4").reshape(513, 513)
    tag = f"A-signature-{frame}-{frame}"
    (_, pose, _, reference, _), = [c for c in cases(kit, heights, None) if c[0] == tag]
    assert np.max(np.abs(np.asarray(pose) - shot["pose"])) < .001
    terrain = work / "inputs/R16"
    pack = Package((terrain / "QINDEX.BIN").read_bytes(), (terrain / "QGEOM.BIN").read_bytes())
    patterns = [np.array(topology(16, m)[0], dtype=np.int32).reshape(-1, 3) for m in range(16)]
    meshes = []
    emitted = {int(m): int(t) for m, t in re.findall(r'\{strip16_(\d+), \d+, (\d+), \d+\}',
                                                      (DVD / "regular/regular_patterns.hpp").read_text())}
    for key, mask in shot["draw"].items():
        node = int(key)
        assert shot["cut"][key] == mask
        x, z, width, _ = pack.rect[node]
        u = np.arange(17) * (width // 16)
        xx, zz = np.meshgrid(2 * (x + u) - 512, 2 * (z + u) - 512)
        vertices = np.column_stack((xx.ravel(), pack.grids[node].ravel(), zz.ravel()))
        meshes.append((vertices, patterns[mask]))
    cam = Depth(work / "helpers")
    cam.set_camera(pose)
    native, drawn = image(cam, reference), image(cam, meshes)
    sky = sky_depth(cam)
    am, qm = visible_ground(native, sky), visible_ground(drawn, sky)
    aa, qq = np.where(am, native, 0), np.where(qm, drawn, 0)
    near = metrics(cam, aa, qq)["radial"]["0"]
    missing, extra = am & ~qm, qm & ~am
    beyond = inner(am) & inner(~qm)
    rgb = np.zeros((*am.shape, 3), dtype="B")
    rgb[am & qm], rgb[missing], rgb[extra] = (110, 110, 110), (238, 54, 94), (245, 181, 66)
    Image.fromarray(np.concatenate((view(aa), view(qq), rgb), axis=1)).save(capture / "decoded/depth.png")
    receipt = json.loads((capture / "guest/run.json").read_text())
    assert not receipt["hostfs"] and receipt["passed"]
    result = dict(frame=frame, reference=tag, pose=shot["pose"], published=len(shot["cut"]),
                  drawn=len(shot["draw"]), records=shot["records"],
                  triangles=sum(emitted[m] for m in shot["draw"].values()), admissionLimit=15000,
                  nearP95=near["p95"], nearReference=near["A"], nearShared=near["joint"],
                  nearMissing=near["missing"], nativeOnly=int(missing.sum()),
                  nativeOnlyBeyondBothEdges2px=int(beyond.sum()), extra=int(extra.sum()),
                  rgbSHA256=shot["rgbSHA256"], disc=receipt["image_sha256"],
                  payload=receipt["payload_sha256"], elf=receipt["embedded_elf"]["sha256"])
    (capture / "decoded/depth.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("capture", type=Path, nargs="+")
    parser.add_argument("--cxx", type=Path, default=os.environ.get("CXX"))
    args = parser.parse_args()
    work = args.work.resolve()
    helpers = work / "helpers"
    helpers.mkdir(exist_ok=True)
    if args.cxx:
        os.environ["PATH"] = str(args.cxx.parent) + os.pathsep + os.environ.get("PATH", "")
        kit = work / "inputs/kit"
        subprocess.run([sys.executable, "-B", str(kit / "offline/scripts/build_helpers.py"),
                        str(kit / "reference_native/repro/camera"), str(helpers),
                        "--compiler", str(args.cxx)], check=True)
    for capture in args.capture:
        measure(work, capture.resolve())
