"""Rebuild one Stage 3 control disc and boot it using the original measurement tools."""
import argparse
import configparser
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def main(args):
    inputs = args.inputs.resolve()
    stage1 = inputs / "stage1"
    stage3 = inputs / "stage3"
    host = stage1 / "reference_native/repro"
    sys.path.insert(0, str(host))
    import pcsx2_host

    cache = args.cache.resolve()
    pcsx2_host.HERE = cache
    runtime, digest = pcsx2_host.isolated_executable(args.pcsx2.resolve(strict=True))
    case = stage3 / "controls" / args.variant / args.case
    expected = json.loads((case / "test.layout.json").read_bytes())
    old_run = json.loads((case / "guest/run.json").read_bytes())
    if digest != old_run["pcsx2_sha256"]:
        raise ValueError("This control requires the archived PCSX2 version.")
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.optionxform = str
    config.read(stage3 / "runtime/cold/legacy-1/guest/settings.ini", encoding="utf-8-sig")
    (args.bios / config["Filenames"]["BIOS"]).resolve(strict=True)
    config["Folders"]["Bios"] = str(args.bios.resolve())
    config["EmuCore/GS"]["Adapter"] = ""
    ini = runtime.parent / "inis/PCSX2.ini"
    ini.parent.mkdir(exist_ok=True)
    with ini.open("w", encoding="utf-8", newline="\n") as f:
        config.write(f)

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    iso = out / "test.iso"
    disc = stage1 / "disc"
    run = [sys.executable, "-B"]
    pack = inputs / "recovered/recovery/R16"
    elf, symbols = (path.resolve(strict=True) for path in (args.elf, args.symbols))
    actual = [hashlib.sha256(path.read_bytes()).hexdigest() for path in (elf, symbols)]
    if not args.fresh:
        members = json.loads((stage3 / "builds/diagnostic-members.json").read_bytes())
        if actual != [members[f"{args.variant}/{name}"]["sha256"] for name in ("t2m.elf", "t2m.elf.sym")]:
            raise ValueError("The ELF and symbol file must match this archived configuration.")
    else:
        # A fresh builder saves the complete ELF before stripping the disc copy.
        # Compare its loadable segments, so a different build's symbols are refused.
        import struct

        def loaded_segments(path):
            data = path.read_bytes()
            if data[:6] != b"\x7fELF\x01\x01":
                raise ValueError(f"Expected a little-endian ELF32: {path}")
            entry, phoff = struct.unpack_from("<II", data, 24)
            stride, count = struct.unpack_from("<HH", data, 42)
            segments = []
            for i in range(count):
                kind, off, addr, _, size, mem, flags, _ = struct.unpack_from("<8I", data, phoff + i * stride)
                if kind == 1:
                    segments.append((addr, mem, flags, data[off:off + size]))
            if not segments:
                raise ValueError(f"Missing loadable segments: {path}")
            return entry, segments

        if loaded_segments(elf) != loaded_segments(symbols):
            raise ValueError("Full symbol ELF does not match the disc ELF.")
    sidecars = sorted(case.glob("*.CFG"), key=lambda path: expected["files"][path.name]["lba"])
    for path in sidecars:
        shutil.copyfile(path, out / path.name)
    roots = [arg for path in sidecars for arg in ("--root-file", f"{path.name}={out / path.name}")]
    subprocess.run([*run, disc / "build_disc.py", "--repo", args.repo.resolve(), "--assets", args.assets.resolve(),
                    "--elf", elf, "--index", pack / "QINDEX.BIN", "--geometry", pack / "QGEOM.BIN",
                    "--output", iso, *roots], check=True, env=dict(os.environ, CXX=str(args.cxx.resolve(strict=True))))
    if not args.fresh and hashlib.sha256(iso.read_bytes()).hexdigest() != expected["sha256"]:
        raise ValueError(f"The archived {args.variant}/{args.case} disc did not reproduce.")
    subprocess.run([*run, disc / "run_disc.py", "--iso", iso, "--out", out / "guest", "--host-tools", host,
                    "--cache", cache, "--pcsx2", runtime, "--renderer", "d3d11", "--unlimited", "--verify-entry",
                    "--mailbox", "qdvd_mailbox", "--symbols", symbols, "--timeout", "240"], check=True)
    subprocess.run([*run, disc / "analyze_block_v1.py", out / "guest/payload.bin"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs", "repo", "assets", "elf", "symbols", "pcsx2", "bios", "cache", "cxx", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--variant", choices=("S2b", "S3b"), required=True)
    parser.add_argument("--case", choices=("cold", "ready", "fault"), required=True)
    parser.add_argument("--fresh", action="store_true", help="Use a new ELF and the full symbol file from the same build.")
    main(parser.parse_args())
