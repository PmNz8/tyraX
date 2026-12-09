"""Verify the frozen Compact payload and optionally unpack it to a new directory."""
from pathlib import Path
import gzip, hashlib, json, sys, zipfile

HERE=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()

def verify(dest=None):
    info=json.loads((HERE/'manifest.json').read_bytes())
    for name,digest in info['artifacts'].items():
        assert sha((HERE/name).read_bytes())==digest,name
    with zipfile.ZipFile(HERE/'compact-recovery.zip') as archive:
        assert set(archive.namelist())==set(info['files'])
        for name,digest in info['files'].items():
            assert sha(archive.read(name))==digest,name
        elf=archive.read('build/H2.elf')
        assert sha(elf)==info['elf']
        assert sha(archive.read('build/libtyra.a'))==info['library']
        for case in ('T1-1','play'):
            layout=json.loads(archive.read(case+'/H2.layout.json'))
            data=archive.read('T1-1/H2.iso') if case=='T1-1' else gzip.decompress((HERE/'../results/H2-compact.iso.gz').read_bytes())
            assert sha(data)==layout['sha256']==info['iso'][case]
            assert ('STAGE2.CFG' in layout['files'])==(case=='T1-1')
            for name in ('TYRAX.ELF','HEIGHT.BIN','H2.CFG','STAGE2.CFG'):
                if name not in layout['files']:continue
                entry=layout['files'][name]
                start=2048*entry['lba']
                payload=data[start:start+entry['size']]
                assert sha(payload)==entry['sha256']
                if name=='TYRAX.ELF':assert payload==elf
                elif name=='HEIGHT.BIN':assert sha(payload)==info['height']
                else:assert payload==archive.read(case+'/'+name)
        if dest:
            dest.mkdir(parents=True,exist_ok=False)
            archive.extractall(dest)
            (dest/'play/H2.iso').write_bytes(data)
    print(len(info['files']),'files verified, same ELF on both discs',info['elf'])

if __name__=='__main__':verify(Path(sys.argv[1]) if len(sys.argv)>1 else None)
