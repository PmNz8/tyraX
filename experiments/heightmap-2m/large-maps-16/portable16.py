"""Check the extracted owner delivery without relying on the original map or MinGW."""
import shutil
import sys
from pathlib import Path
from paths16 import *


def audit():
    import numpy,PIL,psutil
    assert sys.flags.no_site
    root=WORK.parent
    assert MAP==root/"local/inputs" and GATE==root/"bundle"
    assert MODELS==GATE/"models" and Path(os.environ["PS2DEV"]).resolve()==GATE/"tools/ps2dev"
    assert Path(numpy.__file__).is_relative_to(root/"modules")
    assert Path(PIL.__file__).is_relative_to(root/"modules")
    assert Path(psutil.__file__).is_relative_to(GATE/"tools/py")
    host=Path(shutil.which("g++")).resolve()
    assert host==root/"local/tools/mingw64/bin/g++.exe"
    index=read_json(root/"local/INDEX16.json")
    assert len(index)>2
    for name,r in index.items():
        p=(root/"local"/name).resolve()
        assert p.is_relative_to(root/"local") and p.is_file()
        assert p.stat().st_size==r["bytes"] and sha(p)==r["sha256"],name
    public=root/"receipts"
    src=read_json(public/"SOURCES.json")
    built=read_json(RESULTS/"rebuilt-minC-C16.json")
    assert src["archive"]==built["archive"] and src["commit"]==built["source"]
    assert src["disc"]==read_json(WORK/"candidate.json")
    assert src["disc"]["sha256"]==built["disc"]==sha(WORK/"candidate.iso")
    assert set(src["release"])==set(built["regenerated"])
    assert read_json(RESULTS/"foundation16.json")==read_json(public/"foundation16.json")
    for a in ("minC","C16"):
        assert built["programs"][a]==src["builds"][a]["elf"]==sha(WORK/"builds"/a/"H6.elf")
    record=dict(artifacts=built,public=sha(public/"SOURCES.json"),
                compiler=sha(host),offlineInventory=sha(root/"local/INDEX16.json"),checked=len(index),
                deployment=sha(WORK/"candidate.json"),python=sys.version,site=False,
                modules=dict(numpy=numpy.__version__,pillow=PIL.__version__,psutil=psutil.__version__),
                roots=dict(map=MAP.relative_to(root).as_posix(),compiler=host.relative_to(root).as_posix(),
                    kit=GATE.relative_to(root).as_posix()))
    save_json(RESULTS/"portable16.json",record)
    print("Portable rebuild",len(index),built["disc"])


if __name__=="__main__":audit()
