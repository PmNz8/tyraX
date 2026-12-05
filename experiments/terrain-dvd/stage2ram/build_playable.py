"""Add a fixed 1,172-byte sampling area to the unmeasured user flight build."""
import argparse,shutil,subprocess,sys,tempfile
from pathlib import Path
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("kit","src","repo","library","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="tx-regular-headroom-") as tmp:
        dst=Path(tmp)/"overlay"
        shutil.copytree(a.src,dst,ignore=shutil.ignore_patterns("__pycache__"))
        (dst/"overlay.py").rename(dst/"original_overlay.py")
        shutil.copyfile(Path(__file__).with_name("playable_overlay.py"),dst/"overlay.py")
        cmd=[sys.executable,"-B",Path(__file__).resolve().parents[1]/"quiet/build_fixture.py","--project","s2final","--src",dst]
        for n in ("kit","repo","library","out"):cmd+=["--"+n,getattr(a,n)]
        subprocess.run(cmd,check=True)
