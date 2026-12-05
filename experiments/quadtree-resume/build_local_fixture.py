"""Recompile the Stage 3 game from recovered source, the recorded EE options and a local quiet library."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def build(args):
    stage1 = args.stage1.resolve(strict=True)
    original = args.project.resolve(strict=True)
    archive = json.loads((stage1 / "buildkit/inputs.json").read_bytes())["projects"][original.name]
    required = {p: h for p, h in archive["inputs"].items() if p.startswith(("inc/", "src/"))}
    missing = [p for p in required if not (original / p).is_file() and Path(p).suffix in (".h", ".hpp", ".cpp")]
    changed = [p for p, h in required.items() if (original / p).is_file() and digest(original / p) != h]
    if missing or changed:
        raise ValueError(f"{original.name}: missing original sources {sorted(missing)}; digest mismatches {sorted(changed)}")
    sdk = args.ps2dev.resolve(strict=True)
    ee = sdk / "ee/bin"
    gcc = ee / "mips64r5900el-ps2-elf-g++.exe"
    strip = ee / "mips64r5900el-ps2-elf-strip.exe"
    lib = args.library.resolve(strict=True)
    quiet = json.loads((lib.parent / "library.json").read_bytes())
    if digest(lib) != quiet["quietSHA256"] or digest(gcc) != quiet["compilerSHA256"]:
        raise ValueError("The quiet library or EE compiler differs from the local quiet build receipt.")
    project = args.repo.resolve(strict=True)
    overlay = args.overlay.resolve(strict=True)
    sys.path.insert(0, str(overlay))
    from overlay import overlay as apply_overlay

    engine = (project / "vendor/tyra/engine/inc").as_posix()

    def expand(arg):
        return arg.replace("{ps2dev}", sdk.as_posix()).replace("{engine}", engine).replace("{library}", lib.parent.as_posix())

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bin_dir = out / "bin"
    bin_dir.mkdir()
    elf = bin_dir / "t2m.elf"
    symbols = bin_dir / "t2m.elf.sym"
    env = dict(os.environ, PATH=os.pathsep.join((str(ee), str(sdk / "bin"), os.environ.get("PATH", ""))))
    commands = []
    with tempfile.TemporaryDirectory(prefix="tyrax-source-") as temp, (out / "build.log").open("wb") as log:
        fixture = Path(temp)
        for rel in required:
            path = original / rel
            if path.is_file():
                dest = fixture / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dest)
        apply_overlay(original, fixture)

        def run(args):
            cmd = list(map(str, args))
            commands.append(cmd)
            log.write((subprocess.list2cmdline(cmd) + "\n").encode())
            log.flush()
            subprocess.run(cmd, cwd=fixture, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)

        recorded = {**archive["compile"], **archive["optional_compile"]}
        # All three archived C++ command lines have the same compile switches.
        # Use the per-file record when present; reuse those switches for each
        # remaining .cpp named on the frozen link line.
        switches = {tuple(args[:args.index("-MF")]) for args in recorded.values()}
        if len(switches) != 1:
            raise ValueError("Recorded units use different common flags; recover their individual compile commands.")
        common = list(next(iter(switches)))
        link = [expand(arg) for arg in archive["link"]]
        for obj in [arg for arg in link if arg.endswith(".o")]:
            unit = "src/" + Path(obj).relative_to("obj-stage2").with_suffix(".cpp").as_posix()
            flags = recorded.get(unit, [*common, "-MF", Path(obj).with_suffix(".d").as_posix(), "-c", "-o", obj, unit])
            (fixture / obj).parent.mkdir(parents=True, exist_ok=True)
            run([gcc, "-I" + str(overlay), "-I" + str(fixture), *map(expand, flags)])
        link[link.index("-o") + 1] = str(elf)
        link[link.index("-ltyra")] = str(lib)
        run([gcc, "-Xlinker", "-Map", "-Xlinker", out / "t2m.map", *link])
        shutil.copyfile(elf, symbols)
        run([strip, "--strip-all", elf])
    sys.path.insert(0, str(stage1 / "disc"))
    from disc_pine import elf_symbol

    manifest = {"project": original.name, "source_digests": {p: h for p, h in required.items() if (original / p).is_file()},
                "compiler_sha256": digest(gcc), "quiet_library_sha256": digest(lib), "commands": commands,
                "overlay_sha256": {p.name: digest(p) for p in sorted(overlay.iterdir()) if p.is_file()},
                "elf_sha256": digest(elf), "symbols_sha256": digest(symbols),
                "qdvd_mailbox": elf_symbol(symbols.read_bytes(), "qdvd_mailbox")}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(elf)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("stage1", "project", "repo", "overlay", "library", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--ps2dev", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "tyra-editor/toolchain/ps2dev")
    try:
        build(parser.parse_args())
    except ValueError as exc:
        sys.exit(str(exc))
