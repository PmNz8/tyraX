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
        if name=='iso9660.cpp':
            # The DVD code in cdvdman reads the type-L path table from 257.
            # Move the actual table and its pointer together, preserving ISO layout.
            assert body.count(b'uint32_t lba = 16 + 2;')==body.count(b'    writePathTable(false);')==1
            body=body.replace(b'uint32_t lba = 16 + 2;',b'uint32_t lba = 257;')
            body=body.replace(b'    writePathTable(false);',
                b'    for(uint32_t i=18;i<ptL;i++) out.write((const char*)zeros.data(), SECTOR);\n    writePathTable(false);')
        (work/name).write_bytes(body)
    writer=work/'write.exe'
    subprocess.run(['g++','-std=c++17','-O2','-static','-I'+str(work),D/'disc_writer.cpp',work/'iso9660.cpp','-o',writer],check=True)
    cnf=work/'SYSTEM.CNF';cnf.write_bytes(b'BOOT2 = cdrom0:\\TYRAX.ELF;1\r\nVER = 1.00\r\n')
    proof=work/'PAGES.SHA';proof.write_bytes(b'71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23  PAGES.BIN\r\n')
    layout=subprocess.check_output([writer,target,cnf,elf,pages,proof],text=True)
    files={}
    with target.open('rb')as f:
        f.seek(16*2048+140);assert int.from_bytes(f.read(4),'little')==257
        f.seek(257*2048);assert f.read(2)==b'\1\0'
        for line,source in zip(layout.splitlines(),[cnf,elf,pages,proof],strict=True):
            name,lba,n=line.split();n=int(n);lba=int(lba);assert n==source.stat().st_size
            f.seek(lba*2048);h=hashlib.sha256()
            for a in range(0,n,1<<22):h.update(f.read(min(1<<22,n-a)))
            assert h.hexdigest()==sha(source)
            files[name]=dict(lba=lba,bytes=n,sha256=h.hexdigest())
    record=dict(sha256=sha(target),bytes=target.stat().st_size,files=files)
    target.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n',newline='\n')
    print(record)
if __name__=='__main__':master(*(Path(x).resolve() for x in sys.argv[1:5]))
