"""Reuse the frozen host ISO writer across a matrix of discs with verified output extents."""
import argparse,hashlib,os,shutil,sys,tempfile
from pathlib import Path
p=argparse.ArgumentParser()
for name in ("kit","repo","elf","assets","index","geometry","output"):
    p.add_argument("--"+name,type=Path,required=True)
p.add_argument("--root-file",action="append",default=[])
a=p.parse_args()
sys.path.insert(0,str(a.kit/"disc"))
import build_disc
compiler=Path(os.environ.get("CXX") or shutil.which("g++") or a.repo/".tyrax-tools/msys64/ucrt64/bin/g++.exe")
h=hashlib.sha256()
for path in (compiler,a.kit/"disc/build_disc.py",a.kit/"disc/disc_writer.cpp",a.repo/"src/iso9660.cpp",a.repo/"src/iso9660.hpp"):
    h.update(path.read_bytes())
cache=Path(tempfile.gettempdir())/"tyrax-regular-iso-writers"
cache.mkdir(exist_ok=True)
writer=cache/(h.hexdigest()+(".exe" if os.name=="nt" else ""))
if not writer.exists():
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        binary=build_disc.compile_writer(a.repo,Path(tmp))
        try:binary.rename(writer)
        except FileExistsError:pass
build_disc.compile_writer=lambda *args:writer
build_disc.build(a)

