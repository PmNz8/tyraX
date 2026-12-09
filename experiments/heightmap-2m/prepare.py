"""Prepare the pinned reference and short Q boots outside the PR5 tree."""
from pathlib import Path
import sys,subprocess,tarfile,json,os
from build import sha,HERE
Q="11db1fc65fd18f7ae529dd27fbc3a1230e95a95a"
w=Path(sys.argv[1]).resolve()
w.mkdir(exist_ok=True,parents=True)
q=w/"q"
if not q.exists():
    subprocess.run(["git","clone","--filter=blob:none","--no-checkout","--single-branch","-b","codex/quadtree-stage7-renderer-delivery","https://github.com/PmNz8/tyraX.git",q],check=True)
    subprocess.run(["git","-C",q,"config","core.autocrlf","false"],check=True)
    subprocess.run(["git","-C",q,"sparse-checkout","set","src","vendor/tyra","experiments"],check=True)
    subprocess.run(["git","-C",q,"checkout","--detach",Q],check=True)
assert subprocess.check_output(["git","-C",q,"rev-parse","HEAD"],text=True).strip()==Q
archive=q/"experiments/terrain-dvd/stage4/fixtures/stage4-inputs.tar.xz"
assert sha(archive)==json.loads((HERE/"inputs/map.json").read_text())["kit"]
if not (w/"inputs").exists():
    with tarfile.open(archive) as tar:tar.extractall(w/"inputs",filter="data")
for key,entry in json.loads((archive.parent/"inputs.json").read_text())["files"].items():
    assert sha(w/"inputs"/key)==entry["sha256"],key
subprocess.run([sys.executable,"-B",q/"experiments/terrain-dvd-stage7/campaign.py",w/"qrun",
                "B-quick-light-1-1","R123L-quick-light-1-1"],check=True)
