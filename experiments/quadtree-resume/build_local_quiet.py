"""Rebuild the VIF report member of a freshly compiled Windows engine archive."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(stock, expected, out, sdk):
    stock, out, sdk = stock.resolve(strict=True), out.resolve(), sdk.resolve(strict=True)
    if stock == out / "libtyra.a" or digest(stock) != expected.lower():
        raise ValueError("Check the stock archive path, its recorded SHA-256 and the output directory.")
    engine = Path(__file__).resolve().parents[2] / "vendor/tyra/engine"
    unit = "src/renderer/core/paths/path1/vif1_queue.cpp"
    name = "vif1_queue.o"
    ee = sdk / "ee/bin"
    cxx = ee / "mips64r5900el-ps2-elf-g++.exe"
    ar = ee / "mips64r5900el-ps2-elf-ar.exe"
    msys = Path(os.environ["TYRAX_MSYS2_ROOT"])
    env = dict(os.environ, PATH=os.pathsep.join(map(str, [ee, sdk / "bin", msys / "mingw32/bin", os.environ["PATH"]])))
    flags = ["-D_EE", "-G0", "-Wall", "-O3", "-Iinc"]
    flags += ["-I" + (sdk / "ps2sdk" / sub / "include").as_posix() for sub in ("ee", "common", "ports")]
    quiet = "-DTYRA_DISABLE_VIF_ARENA_REPORT=1"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as directory:
        temp = Path(directory)
        obj = temp / name
        archive = temp / "libtyra.a"
        def members(lib):
            return subprocess.check_output([ar, "t", lib], env=env).decode().splitlines()
        def extract(lib):
            subprocess.run([ar, "x", lib, name], cwd=temp, env=env, check=True)
            return obj.read_bytes()
        def compile_member(extra):
            subprocess.run([cxx, *flags, *extra, "-c", "-o", obj, unit], cwd=engine, env=env, check=True)
            return obj.read_bytes()
        listing = members(stock)
        if listing.count(name) != 1:
            raise ValueError("Expected one vif1_queue.o in the fresh engine.")
        original = extract(stock)
        if compile_member([]) != original or b"FRAMEARENA frames=" not in original:
            raise ValueError("The stock VIF object did not reproduce with its report enabled.")
        replacement = compile_member([quiet])
        if b"FRAMEARENA frames=" in replacement:
            raise ValueError("The quiet VIF object still contains the report.")
        shutil.copyfile(stock, archive)
        subprocess.run([ar, "rD", archive, obj], env=env, check=True)
        if members(archive) != listing or extract(archive) != replacement:
            raise ValueError("Quiet archive member verification failed.")
        receipt = {"stockSHA256": expected.lower(), "quietSHA256": digest(archive),
                   "stockObjectSHA256": hashlib.sha256(original).hexdigest(),
                   "quietObjectSHA256": hashlib.sha256(replacement).hexdigest(),
                   "source": unit, "sourceSHA256": digest(engine / unit), "compilerSHA256": digest(cxx),
                   "compiler": str(cxx), "compileDirectory": str(engine), "quietFlags": [*flags, quiet],
                   "archiver": str(ar), "archiveMembers": len(listing)}
        (temp / "library.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        archive.replace(out / archive.name)
        (temp / "library.json").replace(out / "library.json")
    print(receipt["quietSHA256"], out / "libtyra.a")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--stock-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ps2dev", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "tyra-editor/toolchain/ps2dev")
    args = parser.parse_args()
    build(args.stock, args.stock_sha256, args.out, args.ps2dev)
