"""Persist the original four executable/symbol pairs from the verified Stage 1 build tree."""
import argparse,hashlib,io,json,tarfile
from pathlib import Path
def pack(stage1,out,archive):
    expected=json.loads((out/"elf-symbols-sha256.json").read_text())
    archive.parent.mkdir(parents=True,exist_ok=True)
    with tarfile.open(archive,"w:xz",preset=5) as tf:
        for unit,files in expected.items():
            for n,sha in files.items():
                p=stage1/"build-check"/unit/"bin"/n
                data=p.read_bytes()
                assert hashlib.sha256(data).hexdigest()==sha
                info=tarfile.TarInfo(unit+"/"+n)
                info.size=len(data);info.mode=0o644;info.mtime=0
                tf.addfile(info,io.BytesIO(data))
    with tarfile.open(archive,"r|xz") as tf:
        verified=0
        for member in tf:
            unit,name=member.name.split("/")
            assert hashlib.file_digest(tf.extractfile(member),"sha256").hexdigest()==expected[unit][name]
            verified+=1
    assert verified==8
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("stage1",type=Path);p.add_argument("out",type=Path);p.add_argument("archive",type=Path)
    a=p.parse_args();pack(a.stage1,a.out,a.archive)
