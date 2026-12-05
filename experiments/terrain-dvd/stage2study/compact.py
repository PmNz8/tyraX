"""Pack related diagnostic ELFs together and retain PINE symbols for the playable and measured ELFs."""
import hashlib,io,json,lzma,subprocess,tarfile,tempfile
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from verify_stage2 import main as verify

def describe(data):return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
def package(directory,archive,objcopy,elf_symbol):
    manifest=json.loads((directory/"manifest.json").read_bytes())
    entries=manifest["files"].copy();manifest["files"]=entries
    replacements={};expand={}
    with tempfile.TemporaryDirectory(dir=archive.parent) as temp:
        temp=Path(temp);solid=temp/"diagnostic-builds.tar.xz"
        with lzma.open(solid,"wb",preset=6) as xz,tarfile.open(fileobj=xz,mode="w|",format=tarfile.USTAR_FORMAT) as tar:
            builds=[n for n in entries if n.startswith(("quiet/builds/","ram/builds/")) and n.endswith((".elf",".elf.sym"))]
            for name in sorted(builds,key=lambda s:(s.endswith(".sym"),s)):
                path=directory/name;data=path.read_bytes()
                if name.endswith(".sym"):
                    thin=temp/"fixture-symbols.elf"
                    subprocess.run([objcopy,"--extract-symbol",path,thin],check=True)
                    data=thin.read_bytes()
                    assert elf_symbol(data,"qdvd_mailbox")==elf_symbol(path.read_bytes(),"qdvd_mailbox")
                    manifest["external"]["full-debug/"+name]=dict(entries[name],local=str(path))
                expand[name]=describe(data);del entries[name]
                info=tarfile.TarInfo(name);info.size=len(data);info.mtime=0
                tar.addfile(info,io.BytesIO(data))
        replacements["diagnostic-builds.tar.xz"]=solid.read_bytes()
        manifest["optionalExpansions"]=expand
        for name in ("game/Skalna-Dolina-etap2.elf.sym","runtime/measurement.elf.sym"):
            path=directory/name;thin=temp/"symbols.elf";subprocess.run([objcopy,"--extract-symbol",path,thin],check=True)
            data=thin.read_bytes()
            for sym in ("qdvd_mailbox","terrainFlightSample"):
                assert elf_symbol(data,sym)==elf_symbol(path.read_bytes(),sym)
            replacements[name]=data
        for name,data in replacements.items():entries[name]=describe(data)
        manifest["edition"]="Compact ZIP. Auxiliary ELFs and PINE symbols can be expanded with restore_fixtures.py."
        replacements["manifest.json"]=(json.dumps(manifest,indent=2)+"\n").encode()
        tmp=archive.with_suffix(".partial.zip")
        with ZipFile(tmp,"w",compression=ZIP_DEFLATED,compresslevel=9,allowZip64=True) as z:
            for name in sorted({*entries,"manifest.json"}):
                data=replacements[name] if name in replacements else (directory/name).read_bytes()
                info=ZipInfo(name,(2026,1,1,0,0,0))
                z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
        verify(tmp)
        tmp.replace(archive)

