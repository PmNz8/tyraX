"""Build a reproducible full-map disc using the repo writer. No page repack."""
from pathlib import Path
import json,sys,hashlib,subprocess
D=Path(__file__).resolve().parent
def sha(f):
    with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def master(src,work,elf,target):
    work.mkdir(parents=True,exist_ok=True)
    assert not target.exists()
    pages=src/'pages64.bin'
    assert sha(pages)=='71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23'
    for name in ['iso9660.hpp','iso9660.cpp']:
        f=D/'kit'/name
        body=f.read_bytes() if f.exists() else subprocess.check_output(['git','show','916efa70f482d380598ce5ebaf5dd5c67435b15a:src/'+name],cwd=D)
        # Fix both the date and timezone of the ISO directory records.
        body=body.replace(b'std::time(nullptr)',b'1767225600').replace(b'localtime_s(&img.now',b'gmtime_s(&img.now').replace(b'std::localtime(&nowT)',b'std::gmtime(&nowT)')
        (work/name).write_bytes(body)
    writer=work/'write.exe'
    subprocess.run(['g++','-std=c++17','-O2','-static','-I'+str(work),D/'disc_writer.cpp',work/'iso9660.cpp','-o',writer],check=True)
    cnf=work/'SYSTEM.CNF';cnf.write_bytes(b'BOOT2 = cdrom0:\\HMAP_006.06;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n')
    layout=subprocess.check_output([writer,target,cnf,elf,pages],text=True)
    files={}
    with target.open('rb')as f:
        for line,source in zip(layout.splitlines(),[cnf,elf,pages],strict=True):
            name,lba,n=line.split();n=int(n);lba=int(lba);assert n==source.stat().st_size
            f.seek(lba*2048);h=hashlib.sha256()
            for a in range(0,n,1<<22):h.update(f.read(min(1<<22,n-a)))
            assert h.hexdigest()==sha(source)
            files[name]=dict(lba=lba,bytes=n,sha256=h.hexdigest())
    record=dict(sha256=sha(target),bytes=target.stat().st_size,files=files)
    target.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n',newline='\n')
    print(record)
if __name__=='__main__':master(*(Path(x).resolve() for x in sys.argv[1:5]))
