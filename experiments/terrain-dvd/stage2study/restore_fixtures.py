"""Expand the optional diagnostic builds after extracting the compact Stage 2 ZIP."""
import argparse, hashlib,json,tarfile
from pathlib import Path

def main(root):
    root=root.resolve();m=json.loads((root/"manifest.json").read_bytes())
    if not m.get("optionalExpansions"):
        print("The full delivery already contains the diagnostic builds.");return
    expected=m["optionalExpansions"]
    with tarfile.open(root/"diagnostic-builds.tar.xz","r:xz") as tar:
        seen=set()
        for member in tar:
            name=member.name;dst=(root/name).resolve()
            if name in seen or name not in expected or not member.isfile() or not dst.is_relative_to(root):raise ValueError(name)
            data=tar.extractfile(member).read()
            if hashlib.sha256(data).hexdigest()!=expected[name]["sha256"] or len(data)!=expected[name]["bytes"]:raise ValueError(name)
            if dst.exists() and dst.read_bytes()!=data:raise ValueError(f"Existing file differs: {dst}")
            dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data);seen.add(name)
    if seen!=set(expected):raise ValueError("Incomplete diagnostic build set")
    print(f"Restored and verified {len(seen)} optional build files.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("directory",type=Path,nargs="?",default=Path(__file__).parent);main(p.parse_args().directory)

