"""Verify the regenerated height table and four host camera paths against the archives."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(args):
    inputs = args.inputs.resolve()
    native = inputs / "stage1/reference_native"
    sys.path.insert(0, str(inputs / "stage1/disc"))
    from disc_pine import elf_symbol

    ref = json.loads((inputs / "stage2/reference/embedded-A-grid.json").read_bytes())
    members = json.loads((inputs / "stage3/builds/diagnostic-members.json").read_bytes())
    header = args.header.read_bytes()
    if sha(header) != ref["header_sha256"]:
        raise ValueError("Regenerated height header differs from the native reference.")
    count = ref["f32_samples"]
    table = header.split(f"HM_0_HEIGHTS[{count}] = {{".encode(), 1)[1].split(b"};", 1)[0]
    # The archived host camera tool converts the literals using host FP32.
    # The EE compiler rounded some literals differently and the archive
    # independently identifies that complete in-ELF table.
    host_grid = struct.pack(f"<{count}f", *map(float, re.findall(rb"([-+0-9.eE]+)F\b", table)))
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    receipt = {"height_header_sha256": sha(header), "host_grid_sha256": sha(host_grid),
               "samples": count, "ELFs": {}}
    executables = {arm: args.fixtures / arm / "t2m.elf" for arm in ("S2b", "S3b")}
    executables["PR2 source donor"] = args.donor_elf
    for arm, path in executables.items():
        elf = path.read_bytes()
        symbols = path.with_suffix(".elf.sym").read_bytes()
        for name, data in (("t2m.elf", elf), ("t2m.elf.sym", symbols)):
            if arm in ("S2b", "S3b") and sha(data) != members[f"{arm}/{name}"]["sha256"]:
                raise ValueError(f"{arm}/{name} differs from its manifest.")
        address = elf_symbol(symbols, ref["symbol"]["name"])
        start, = struct.unpack_from("<I", elf, 28)
        stride, number = struct.unpack_from("<HH", elf, 42)
        for i in range(number):
            kind, offset, addr, _, size, *_ = struct.unpack_from("<8I", elf, start + i * stride)
            if kind == 1 and addr <= address <= addr + size - len(host_grid):
                offset += address - addr
                ee_grid = elf[offset:offset + len(host_grid)]
                if sha(ee_grid) != ref["embedded_f32_sha256"]:
                    raise ValueError(f"{arm} contains a different collision grid.")
                receipt["ELFs"][arm] = {"elf_sha256": sha(elf), "symbols_sha256": sha(symbols),
                                        "symbol_address": address, "elf_file_offset": offset}
                break
        else:
            raise ValueError(f"{arm}: height table outside loadable segments.")
    delta = [abs(a[0] - b[0]) for a, b in zip(struct.iter_unpack("<f", host_grid), struct.iter_unpack("<f", ee_grid))]
    different = sum(x != 0 for x in delta)
    if (different, max(delta)) != (ref["expected_header_to_binary_rounded_values"], ref["header_rounding_delta_max_m"]):
        raise ValueError("Host-to-EE rounding differs from the native reference.")
    receipt.update(ee_grid_sha256=sha(ee_grid), host_to_ee_different_samples=different,
                   host_to_ee_max_delta_metres=max(delta))
    (out / "embedded-ee-heights.f32le").write_bytes(ee_grid)
    cxx = args.cxx.resolve(strict=True)
    env = dict(os.environ, PATH=str(cxx.parent) + os.pathsep + os.environ.get("PATH", ""))
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp) / "reference-poses.exe"
        csv_path = Path(temp) / "routes.csv"
        grid_path = Path(temp) / "host-heights.f32le"
        grid_path.write_bytes(host_grid)
        subprocess.run([cxx, "-std=c++20", "-O2", "-static", "-I", native / "repro/camera",
                        native / "repro/reference_poses.cpp", "-o", exe], env=env, check=True)
        subprocess.run([exe, grid_path, csv_path], env=env, check=True)
        rows = csv_path.read_bytes()
    archived = gzip.decompress((native / "comparison/route-windows.csv.gz").read_bytes())
    if rows.replace(b"\r\n", b"\n") != archived.replace(b"\r\n", b"\n"):
        raise ValueError("Camera poses or draw/build/keep windows differ from the native archive.")
    (out / "route-windows.csv.gz").write_bytes(gzip.compress(rows, mtime=0))
    receipt.update(archive_csv_sha256=sha(archived), generated_csv_sha256=sha(rows),
                   poses_per_route=dict(Counter(row["route"] for row in csv.DictReader(io.StringIO(rows.decode())))))
    (out / "routes.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(receipt["poses_per_route"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs", "header", "fixtures", "donor-elf", "cxx", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    check(parser.parse_args())
