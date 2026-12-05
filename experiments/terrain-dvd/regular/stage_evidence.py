"""Collect the small experiment evidence without copying redundant geometry payloads."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


def main(args):
    out=args.out;out.mkdir(exist_ok=True,parents=True)
    for p in sorted(args.offline.rglob('*')):
        if not p.is_file() or p.suffix.lower() in ('.bin','.dll'):continue
        rel=p.relative_to(args.offline);target=out/rel
        target.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(p,target)
    files={}
    for p in sorted(out.rglob('*')):
        if p.is_file() and p!=out/'sha256.json':
            with p.open('rb') as f:files[p.relative_to(out).as_posix()]=hashlib.file_digest(f,'sha256').hexdigest()
    (out/'sha256.json').write_text(json.dumps(files,indent=2)+'\n')


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('offline',type=Path);a.add_argument('out',type=Path);main(a.parse_args())

