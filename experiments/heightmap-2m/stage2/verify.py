"""Standard-library integrity and play-image check for the Stage 2 package."""
import gzip,hashlib,json,sys,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
result=here/'results'
def sha(data):return hashlib.sha256(data).hexdigest()
def restore(target):
    for line in (result/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split()
        assert sha((result/name).read_bytes())==digest,name
    m=json.loads((result/'manifest.json').read_bytes())
    for name,digest in m['code'].items():
        assert sha((here/name).read_bytes().replace(b'\r\n',b'\n'))==digest,name
    assert sha((here.parent/'inputs/HEIGHT.BIN').read_bytes())==m['height']
    with zipfile.ZipFile(result/'measurements.zip') as archive:
        assert archive.testzip() is None
        for case,record in m['cases'].items():
            if record['transfer']:
                assert sha(archive.read(case+'/guest/payload.bin'))==record['transfer'],case
            assert json.loads(archive.read(case+'/H2.layout.json'))['sha256']==record['iso']
        layout=json.loads(archive.read('runs/s2-compact/play/H2.layout.json'))
    image=gzip.decompress((result/'H2-compact.iso.gz').read_bytes())
    assert sha(image)==layout['sha256']
    assert 'STAGE2.CFG' not in layout['files']
    for name,digest in [('HEIGHT.BIN',m['height']),('TYRAX.ELF',m['builds']['compact']['elf'])]:
        f=layout['files'][name]
        pos=2048*f['lba']
        assert sha(image[pos:pos+f['size']])==digest
    target.mkdir(exist_ok=True,parents=True)
    file=target/'H2-compact.iso'
    if file.exists():assert file.read_bytes()==image
    else:file.write_bytes(image)
    print(len(m['cases']),'verified receipts,',file,sha(image))
if __name__=='__main__':restore(Path(sys.argv[1]))
