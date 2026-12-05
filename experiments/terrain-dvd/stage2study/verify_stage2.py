"""Verify the complete Stage 2 evidence directory or ZIP with Python's standard library."""
import argparse,hashlib,json
from pathlib import Path
from zipfile import ZipFile

def verify(members,read):
    manifest=json.loads(read("manifest.json"))
    entries=manifest["files"]
    expanded=manifest.get("optionalExpansions",{})
    extra=set(members)-set(entries)-{"manifest.json"}
    if extra-set(expanded) or set(entries)-set(members):raise ValueError("archive membership mismatch")
    for name,row in {**entries,**{n:expanded[n] for n in extra}}.items():
        data=read(name)
        if len(data)!=row["bytes"] or hashlib.sha256(data).hexdigest()!=row["sha256"]:raise ValueError(name)
    return len(entries)
def main(path):
    if path.is_dir():
        names=[p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()]
        count=verify(names,lambda n:(path/n).read_bytes())
    else:
        with ZipFile(path) as archive:
            names=archive.namelist()
            if len(names)!=len(set(names)):raise ValueError("duplicate entries")
            count=verify(names,archive.read)
    print(f"Verified {count} payloads and exact membership in {path}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("path",type=Path,nargs="?",default=Path(__file__).parent);main(p.parse_args().path)

