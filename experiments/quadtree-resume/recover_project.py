"""Recover authentic project files against the frozen link and native scene inventories."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def recover(args):
    inputs = args.inputs.resolve()
    compact = inputs / "stage1"
    native = read(compact / "reference_native/stage3/manifest.json")["members_sha256"]
    projects = read(compact / "buildkit/inputs.json")["projects"]
    targets = {name: project["inputs"] for name, project in projects.items()}
    targets["native"] = {k: v for k, v in native.items() if k.startswith(
        ("reference/scene/", "repro/camera/", "repro/stage2-tools/")) and "/latency/" not in k}
    needed = {h for files in targets.values() for h in files.values()}
    names = {Path(p).name.lower() for files in targets.values() for p in files}
    found = {}

    def candidate(label, data):
        digest = sha(data)
        if digest in needed:
            found.setdefault(digest, (label, data))
        elif b"\0" not in data and b"\n" in data:
            lf = data.replace(b"\r\n", b"\n")
            for kind, variant in (("LF", lf), ("CRLF", lf.replace(b"\n", b"\r\n"))):
                digest = sha(variant)
                if digest in needed:
                    found.setdefault(digest, (f"{label} [{kind}]", variant))

    # The four packages were already verified. Only open a file from their
    # inventories if its recorded digest is one that the original builder used.
    for package in ("stage1", "stage2", "stage3", "recovered"):
        root = inputs / package
        if package == "recovered":
            inventory = read(root / "SHA256.json")
        else:
            inventory = {key: v["sha256"] for key, v in read(root / "manifest.json")["files"].items()}
        for path, digest in inventory.items():
            if digest in needed and digest not in found:
                data = (root / path).read_bytes()
                if sha(data) != digest:
                    raise ValueError(f"{package}/{path} changed since verification")
                candidate(f"{package}/{path}", data)
        for path in inventory:
            if path.endswith(".zip"):
                with zipfile.ZipFile(root / path) as archive:
                    for member in archive.namelist():
                        if Path(member).name.lower() in names:
                            candidate(f"{package}/{path}!{member}", archive.read(member))
            elif path.endswith(".tar.xz"):
                with tarfile.open(root / path, "r|xz") as archive:
                    for item in archive:
                        if item.isfile() and (item.name in needed or Path(item.name).name.lower() in names):
                            candidate(f"{package}/{path}!{item.name}", archive.extractfile(item).read())

    for label, root in [("disc-assets", args.assets), ("PR2-generated", args.generated),
                        *((f"additional-{i}", path) for i, path in enumerate(args.extra))]:
        for path in sorted(root.resolve(strict=True).rglob("*")):
            if path.is_file() and (path.name.lower() in names or path.name in needed):
                candidate(f"{label}/{path.relative_to(root.resolve()).as_posix()}", path.read_bytes())
    tracked = subprocess.check_output(["git", "-C", str(args.repo), "ls-files", "-z"]).decode().split("\0")
    for rel in tracked:
        if rel and Path(rel).name.lower() in names:
            candidate(f"checkout/{rel}", (args.repo / rel).read_bytes())

    report = {}
    args.out.mkdir(parents=True, exist_ok=True)
    for group, files in targets.items():
        recovered, missing = {}, {}
        for rel, digest in sorted(files.items()):
            if digest not in found:
                missing[rel] = digest
                continue
            source, data = found[digest]
            dest = args.out / group / rel
            if dest.exists() and sha(dest.read_bytes()) != digest:
                raise ValueError(f"Different content at {dest}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            recovered[rel] = {"sha256": digest, "source": source}
        report[group] = {"recovered": recovered, "missing": missing}
        print(f"{group}: {len(recovered)}/{len(files)} verified paths")
    (args.out / "reconstruction.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs", "generated", "assets", "repo", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--extra", type=Path, action="append", default=[], help="Additional extracted project or native kit.")
    recover(parser.parse_args())
