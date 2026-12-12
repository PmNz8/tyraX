"""Verify the archival tree and extract the pinned owner-provided C16b inputs."""
from pathlib import Path
import argparse, sys, json, hashlib, subprocess, zipfile, shutil

HEAD='3e5acca7ef4e6fc27aeaaf09367b358c43bf98c8'
MEASURED='47de9c55069e953f35d32b6c97e734bf2adaf316'
ARCHIVE='c562e65b9c60fbc72903a39113730430168e2d38'
def git(*args):
    # A portable source ZIP may be extracted directly under a drive root.
    repo=Path(__file__).resolve().parents[3]
    subprocess.run(['git','-c','core.autocrlf=false',*args],cwd=repo,check=True)
if __name__!='__main__':raise RuntimeError('Run the verifier directly')
arg=argparse.ArgumentParser(description=__doc__)
arg.add_argument('fresh',type=Path)
arg.add_argument('--owner',type=Path,default=Path('E:/TyraX-PR20-restore/Etap16'))
arg.add_argument('--portable',action='store_true',help='Use the pinned owner checkout without an external Git database or duplicate input tree')
args=arg.parse_args()
base=args.fresh.resolve()
z=args.owner.resolve()
base.mkdir(parents=True,exist_ok=False)
if not args.portable:
 git('merge-base','--is-ancestor',MEASURED,ARCHIVE)
 git('merge-base','--is-ancestor',ARCHIVE,HEAD)
 git('archive','--format=zip','-o',str(base/'pr24-lf.zip'),HEAD+':experiments/heightmap-2m/large-maps-16')
r=base/'proof'
r.mkdir()
(r/'pr24.json').write_bytes(json.dumps(json.loads((Path(__file__).parent/'results/gate17.json').read_bytes())['pr']).encode())
pins={'checkout.zip':'544d753e09dac1b66cf6dd0927d4a040c74355907d551ae2f4fe2a2390e6f78c',
      'receipts.zip':'fb4c34f1bd35ab5c831f8c284896f5d6a3a9e704d2cafb08c4cf11c21d1355d4',
      'odtworzenie.zip':'2b349767d03fd04038715747869c8e24f967355c13859536a04c12414747cc7f',
      'python314.zip':'a49a678da262a4a7e8e03620987e5c1b9b10113080f7e28e527a95815180be9a',
      'offline16.zip':'5260a37af7c369af916573b4ee823dc426d86230867828da4314f4b5f9531dc4'}
verify={}
def check(f,h):
 with f.open('rb') as fp:v=hashlib.file_digest(fp,'sha256').hexdigest()
 print(f, f.stat().st_size, v, flush=True);assert v==h, (f,h,v)
 verify[str(f)]={'bytes':f.stat().st_size,'sha256':v}
def unpack(f,t):
 assert not t.exists()
 with zipfile.ZipFile(f) as a:
  for n in a.namelist():assert (t/n).resolve().is_relative_to(t.resolve())
  a.extractall(t)
for n,h in pins.items():check(z/n,h)
if args.portable:shutil.copyfile(z/'checkout.zip',base/'pr24-lf.zip')
with zipfile.ZipFile(base/'pr24-lf.zip') as a,zipfile.ZipFile(z/'checkout.zip') as b:
 at={n:hashlib.sha256(a.read(n)).hexdigest() for n in a.namelist() if not n.endswith('/')}
 bt={n:hashlib.sha256(b.read(n)).hexdigest() for n in b.namelist() if not n.endswith('/')}
 print('PR files',len(at),len(bt),'differences', [k for k in set(at)|set(bt) if at.get(k)!=bt.get(k)][:24],flush=True)
 assert at==bt
 (r/'pr-files.json').write_text(json.dumps(at,indent=2))
unpack(base/'pr24-lf.zip',base/'pr24')
for n,d in [('receipts.zip','receipts'),('odtworzenie.zip','bundle'),('python314.zip','modules'),('offline16.zip','local')]:
 print('Unpacking',n,flush=True);unpack(z/n,base/d)
check(base/'receipts/source.zip','3724d027cc7537dc05a4800dcdae6e19dfe67051e81a72ae562da22febb33117')
for name,h in [('inputs/gen/H2-32768.f32','f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30'),('inputs/pages64.bin','71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23')]:
 for root in ([base/'local'] if args.portable else [base/'local',z.parent]):check(root/name,h)
(r/'dependencies.json').write_text(json.dumps(verify,indent=2))
print('done',flush=True)
