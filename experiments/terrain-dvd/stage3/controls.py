"""Check both experiment kits, Git history, physical payloads and the Q2 overlay."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
from zipfile import ZipFile
from trace_overlay import generate

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def main(a):
    s1=a.repo/'build-terrain-quadtree-dvd'
    s2=a.repo/'build-terrain-quadtree-etap2'
    z=a.repo/'TyraX-quadtree-DVD-etap2.zip'
    subprocess.run([sys.executable,'-B',str(s2/'verify_stage2.py'),str(z)],check=True)
    subprocess.run(['git','-C',str(a.repo),'bundle','verify',str(s2/'patches/stage2.bundle')],check=True)
    commits=json.loads((s2/'patches/commits.json').read_text())
    for item in commits['patches']:
        assert sha(s2/'patches'/item['file'])==item['sha256']
        tree=subprocess.check_output(['git','-C',str(a.repo),'rev-parse',item['commit']+'^{tree}'],text=True).strip()
        assert tree==item['tree']
    old=json.loads((s2/'reference/verified-inputs.json').read_text())
    inputs={s1/k:v for k,v in old['referenceFilesSHA256'].items()}
    inputs.update({a.repo/'build-terrain-quadtree-dvd.zip':old['fullZipSHA256'],a.repo/'TyraX-quadtree-DVD-kompakt.zip':old['compactZipSHA256'],
        z:'2163b6947817b75da5ec98bb7810162c5f1f717efdeed3daa831cd6cb73e886a',
        s2/'game/Skalna-Dolina-etap2.elf':'c6454c0c270bafe185a346558ecfb9f8358e6410ce52ccc345cd5c5c746ed266',
        s2/'game/Skalna-Dolina-etap2.iso':'ad6968829de27063ea43fc99cd2d908a44f3216329d93e53d538011229eee8cb',
        s2/'runtime/measurement.elf':'d1c54776206a2f2b5f87cd94dc3096704de5aed7666040e9c963a051dd90c579',
        s2/'quiet/library/libtyra.a':'174ad1161ec8916a67acb0c53cf701702682f55198fb6e84f1268cc6fc7a78d3',
        a.pack/'QINDEX.BIN':'229cb861d99abb27f596f03f4ec2db01a4fa421c26f43c4ead58396ad957cbd4',
        a.pack/'QGEOM.BIN':'78d81c8ed7d896835b63ea0234d6ac5f5c8c122a3bda4679d5e3e955eb076228'})
    for path,expected in inputs.items(): assert sha(path)==expected,path
    a.out.mkdir(parents=True,exist_ok=True)
    overlay=a.out/'q2-overlay'
    generate(overlay)
    hashes={p.name:sha(p) for p in overlay.iterdir() if p.is_file()}
    if a.old_overlay:
        for name in hashes:
            path=overlay/name
            if sha(path)==sha(a.old_overlay/name):continue
            normalized=path.read_bytes().replace(b'\r\n',b'\n')
            assert normalized==(a.old_overlay/name).read_bytes(),name
            path.write_bytes(normalized)
        hashes={p.name:sha(p) for p in overlay.iterdir() if p.is_file()}
    with ZipFile(a.repo/'build-terrain-quadtree-dvd.zip') as archive:
        manifest=json.loads(archive.read("manifest.json"))
        for k,r in manifest["files"].items():
            data=archive.read(k)
            assert len(data)==r["bytes"] and hashlib.sha256(data).hexdigest()==r["sha256"]
    (a.out/'controls.json').write_text(json.dumps(dict(stage2=commits['head'],base=commits['base'],trees=len(commits['patches']),
        stage1Members=len(manifest['files']),inputs={str(k):v for k,v in inputs.items()},materializedQ2=hashes),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('repo','pack','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--old-overlay',type=Path)
    main(p.parse_args())
