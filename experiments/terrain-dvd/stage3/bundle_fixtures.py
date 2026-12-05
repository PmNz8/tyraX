"""Solid-compress reproducible measurement ELFs and small address tables for PINE."""
import argparse,hashlib,io,json,subprocess,sys,tarfile
from pathlib import Path
def main(a):
    w=a.work;sys.path.insert(0,str(a.stage1/'disc'))
    from disc_pine import elf_symbol
    d=w/'thin-symbols';d.mkdir(parents=True,exist_ok=True)
    roles={'S1c':'qdvd_mailbox','S2b':'qdvd_mailbox','S3b':'qdvd_mailbox','trace':'qdvd_mailbox',
       'film-S3b':'qfilm_mailbox','ram-S2b':'qcache_mailbox','ram-S3b':'qcache_mailbox','game-S3b':'terrainFlightSample'}
    items={}
    for role,marker in roles.items():
        src=(w/'game/S3b/build' if role=='game-S3b' else w/('build-'+role))/'bin'
        full=src/'t2m.elf.sym';small=d/(role+'.elf.sym')
        subprocess.run([a.objcopy,'--extract-symbol',full,small],check=True)
        assert elf_symbol(full.read_bytes(),marker)==elf_symbol(small.read_bytes(),marker)
        if role!='game-S3b':items[role+'/t2m.elf']=src/'t2m.elf'
        items[role+'/t2m.elf.sym']=small
    receipt={n:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for n,p in items.items()}
    dst=w/'diagnostic-builds.tar.xz'
    with tarfile.open(dst,'w:xz',preset=5) as t:
        for name,path in sorted(items.items(),key=lambda x:(x[0].endswith('.sym'),x[0])):
            b=path.read_bytes();i=tarfile.TarInfo(name);i.size=len(b);t.addfile(i,io.BytesIO(b))
    with tarfile.open(dst,'r:xz') as t:
        assert set(t.getnames())==set(items)
        for n in t.getnames():assert hashlib.sha256(t.extractfile(n).read()).hexdigest()==receipt[n]['sha256']
    (w/'diagnostic-members.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','stage1','objcopy'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
