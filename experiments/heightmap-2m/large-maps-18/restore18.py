"""Verify the offline owner bundle before running any recovered build code.

Bootstrap with CPython 3.14 -I -S. Do not rely on a Git checkout, the original
project directories, a system compiler, a global package set or a PCSX2 install.
"""
import hashlib,json,os,shutil,stat,sys,zipfile
from pathlib import Path,PurePosixPath,PureWindowsPath

RECEIPT='4b67e2232b990a16f70e5bf284deec6fde022f38cc2d404652fc0a9dc94564f1'

def identity(p):
    with p.open('rb') as f:
        return {'bytes':os.fstat(f.fileno()).st_size,'sha256':hashlib.file_digest(f,'sha256').hexdigest()}

def extract(source,out):
    out.mkdir()
    with zipfile.ZipFile(source) as bundle:
        for record in bundle.infolist():
            name=record.filename
            p=PurePosixPath(name)
            if (not name or p.is_absolute() or PureWindowsPath(name).drive or '..' in p.parts
                    or '\\' in name or ':' in name or any(os.path.isreserved(v) for v in p.parts)
                    or stat.S_ISLNK(record.external_attr>>16)):
                raise ValueError(name)
            target=out.joinpath(*p.parts)
            if not target.resolve().is_relative_to(out):raise ValueError(name)
            if record.is_dir():
                target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with bundle.open(record) as r,target.open('xb') as w:shutil.copyfileobj(r,w,1<<20)

def main(root,owner):
    if not __debug__ or sys.version_info[:2]!=(3,14):raise RuntimeError('Use stock Python 3.14 without -O')
    manifest=owner/'wejscie.json'
    if identity(manifest)['sha256']!=RECEIPT:raise ValueError('Wrong owner manifest')
    checks=json.loads(manifest.read_bytes())
    for name,value in checks.items():
        path=owner/name
        if not path.resolve().is_relative_to(owner) or identity(path)!=value:raise ValueError(name)
        print('Owner input OK',name,flush=True)
    root.mkdir(parents=True)
    extract(owner/'etap17.zip',root/'src17')
    extract(owner/'prywatne-modele.zip',root/'models')

if __name__=='__main__':main(*(Path(p).resolve() for p in sys.argv[1:]))
