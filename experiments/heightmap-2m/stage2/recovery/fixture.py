"""Reproduce the Windows B overlay directory expected by the frozen builder."""
import hashlib, shutil, sys
from pathlib import Path
from tempfile import TemporaryDirectory

EXPECTED='e08b39902a59e9e6f214187ec03402f65d1817b8e1866e37097377c10e406713'
LF='a2fe58c6fb302e82'

def digest(folder):
    h=hashlib.sha256()
    for f in sorted(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts):
        h.update(f.relative_to(folder).as_posix().encode()+b'\0')
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()

def prepare(work):
    folder=work/'qrun/s7-overlays'
    dest=folder/EXPECTED[:16]
    if not dest.exists():
        with TemporaryDirectory(dir=folder) as temp:
            path=Path(temp)/'B'
            shutil.copytree(folder/LF,path,ignore=shutil.ignore_patterns('__pycache__'))
            hook=path/'overlay.py'
            hook.write_bytes(hook.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
            assert digest(path)==EXPECTED
            path.rename(dest)
    assert digest(dest)==EXPECTED
    print('Stage 7 overlay verified',EXPECTED)

if __name__=='__main__':prepare(Path(sys.argv[1]).resolve())
