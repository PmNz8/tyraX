"""Attach just the bootstrap pre-expansion hook to a historical policy for the ready-EE A/B."""
import argparse,shutil
from pathlib import Path
from service import ready_fixture
def main(src,out):
    shutil.copytree(src,out,dirs_exist_ok=True);ready_fixture(out)
    # The original manifest describes the input layer; store the composed hashes separately.
    import hashlib,json
    (out/'materialized.json').write_text(json.dumps({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir() if f.is_file() and f.suffix!='.json'},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.src,a.out)
