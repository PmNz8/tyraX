"""Pin the two local Windows extension packages for a site-independent restore."""
from importlib.metadata import distribution
from base64 import urlsafe_b64encode
from paths16 import *
import zipfile
import sys


def snapshot(location):
    modules=read_json(RESULTS/"SOURCES.json")["dependencies"]
    items={}
    for name in ("numpy","Pillow"):
        d=distribution(name)
        assert d.version==modules[name]
        for f in d.files:
            if f.suffix==".pyc" or ".." in f.parts:continue
            assert not f.is_absolute()
            assert f.parts[0] in ("numpy","numpy.libs","PIL") or f.parts[0]==name.lower()+"-"+d.version+".dist-info"
            data=d.locate_file(f).read_bytes()
            if f.hash:
                assert f.hash.mode=="sha256"
                actual=urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
                assert actual==f.hash.value,f
            else:assert f.name=="RECORD"
            assert f.as_posix() not in items
            items[f.as_posix()]=data
    target=location/"python314.zip"
    dest=location/"odzysk/modules"
    assert not dest.exists() and not target.exists()
    with zipfile.ZipFile(target,"x") as z:
        for path,blob in sorted(items.items()):
            z.writestr(zipfile.ZipInfo(path),blob,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
    with zipfile.ZipFile(target) as z:
        assert len(z.namelist())==len(items)
        for key,data in items.items():
            copy=z.read(key)
            assert copy==data
            write(dest/key,copy)
    info=dict(versions=modules,interpreter=sys.version,package=target.name,bytes=target.stat().st_size,
              sha256=sha(target),entries=len(items),external="psutil in odtworzenie.zip/tools/py")
    save_json(RESULTS/"modules16.json",info)
    print(info,flush=True)


if __name__=="__main__":snapshot(Path(sys.argv[1]))
