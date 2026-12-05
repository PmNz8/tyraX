"""Verify Stage 1 before making another terrain package; record the pinned inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    base=args.repo.resolve()
    target=args.out.resolve()
    bundle=base/"TyraX-quadtree-DVD-kompakt.zip"
    full=base/"build-terrain-quadtree-dvd"
    target.mkdir(exist_ok=True,parents=True)
    station=target/"frozen-compact"
    station.mkdir(exist_ok=True)
    with zipfile.ZipFile(bundle) as z:
        if z.testzip(): raise ValueError("compact ZIP CRC check failed")
        z.extractall(station)
    def verify(path):
        result=subprocess.run([sys.executable,"-B",path/"verify_bundle.py"],cwd=path,capture_output=True,check=True)
        return result.stdout.decode()
    check1=verify(station); check2=verify(full)
    subprocess.run([sys.executable,"-B",station/"disc_assets.py","--out",target/"Q4-pack"],check=True)
    files=["manifest.json","builds/rebuild.json","patches/commits.json","patches/meshoptimizer-heightfield.patch","builds/Q4/manifest.json","builds/Q-user4/manifest.json",
        "game/Skalna-Dolina-Q.elf","game/Skalna-Dolina-Q.iso","reference_native/library/libtyra.a","reference_native/game/measured/t2m.elf",
        "reference_native/game/A-playable.elf","reference_native/reference/scene/terrain-main.heights","reference_native/reference/contract.md",
        "reference_native/comparison/route-windows.csv.gz","offline/receipts/embedded-A-grid.json","reference_native/toolchain/versions.json",
        "reference_native/renderer-small/production.patch","reference_native/reports/build-terrain-stage3.zip","reference_native/reports/build-terrain-renderer-small.zip"]
    obj={n:sha(full/n) for n in files}
    assert obj["reference_native/reference/scene/terrain-main.heights"]=="6b0489b10870a6a94896e1145855378f572c4a595ba1a704ca892ec6e0db83c7"
    assert obj["reference_native/library/libtyra.a"]=="1643553c15feaa98dcf52b609065507518eb7946c0e9d75de3668ed65b2c0040"
    out={"compactZipSHA256":sha(bundle),"fullZipSHA256":sha(full.with_suffix(".zip")),"compactVerification":check1,
         "fullVerification":check2,"referenceFilesSHA256":obj,"packedTerrainSHA256":{n:sha(target/"Q4-pack"/n) for n in ["QINDEX.BIN","QGEOM.BIN"]},
         "compactManifestSHA256":sha(station/"manifest.json"),"fullArchive":str(full.with_suffix(".zip"))}
    (target/"verified-inputs.json").write_text(json.dumps(out,indent=2)+"\n")
