"""Verify published data with the standard library and restore the free-flight ISO."""
import gzip,hashlib,json,sys,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
result=here/"results"
def digest(data):return hashlib.sha256(data).hexdigest()
for row in (result/"SHA256SUMS").read_text().splitlines():
    sha,name=row.split()
    assert digest((result/name).read_bytes())==sha,name
meta=json.loads((result/"manifest.json").read_bytes())
for name,sha in meta["code"].items():
    assert digest((here/name).read_bytes().replace(b"\r\n",b"\n"))==sha,name
data=(here/"inputs/HEIGHT.BIN").read_bytes()
assert digest(data)==meta["height"]["sha256"]
with zipfile.ZipFile(result/"measurements.zip") as z:
    assert z.testzip() is None
    for name,item in meta["cases"].items():
        if item["payload_sha256"]:
            assert digest(z.read(name+"/guest/payload.bin"))==item["payload_sha256"]
    layout=json.loads(z.read("runs/H2/play/H2.layout.json"))
iso=gzip.decompress((result/"H2-play.iso.gz").read_bytes())
assert digest(iso)==layout["sha256"]
for name,expected in [("HEIGHT.BIN",digest(data)),("TYRAX.ELF",meta["builds"]["H2-final"]["elf"])]:
    f=layout["files"][name]
    pos=f["lba"]*2048
    assert digest(iso[pos:pos+f["size"]])==expected
dest=Path(sys.argv[1])/"H2-play.iso"
dest.parent.mkdir(exist_ok=True,parents=True)
if dest.exists():assert dest.read_bytes()==iso
else:dest.write_bytes(iso)
print(len(meta["cases"]),"verified cases,",dest,digest(iso))
