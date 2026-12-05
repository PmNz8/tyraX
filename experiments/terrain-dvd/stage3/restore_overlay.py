"""Restore a selected materialized overlay and verify every file against the build inventory."""
import argparse,hashlib,json
from pathlib import Path
def main(root,name,out):
    index=json.loads((root/'overlays/index.json').read_text())
    for filename,digest in index[name].items():
        assert Path(filename).name==filename
        data=(root/'overlays/blobs'/digest).read_bytes()
        assert hashlib.sha256(data).hexdigest()==digest
        out.mkdir(parents=True,exist_ok=True)
        dst=out/filename
        if dst.exists() and dst.read_bytes()!=data:raise FileExistsError(dst)
        dst.write_bytes(data)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('variant');p.add_argument('out',type=Path)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
    a=p.parse_args();main(a.root,a.variant,a.out)
