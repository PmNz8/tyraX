"""Carry the measured control and screening programs forward under immutable identities."""
from matrix16 import *
import zipfile


def import_research():
    old=Path(os.environ["H16_RESEARCH"]).resolve()
    assert old!=WORK and (old/"results/SOURCES.json").exists()
    root=old/"results";prior=read_json(root/"SOURCES.json")
    assert prior["commit"]=="d62d0eb77afbeff0cf1ab7843b63b798e14b2395"
    assert sha(root/"source.zip")==prior["archive"]
    def keep(src,dst,h):
        assert sha(src)==h
        if not dst.exists():write(dst,src.read_bytes())
        assert sha(dst)==h
    with zipfile.ZipFile(root/"source.zip") as z:
        for name,build in prior["builds"].items():
            arm=("pre_"+name) if name in prior["release"] else name
            p=WORK/"builds"/arm
            for key,field in (("build.json","receipt"),("map.json","layout"),("H6.elf","elf")):
                keep(old/"builds"/name/key,p/key,build[field])
                if field!="elf":keep(p/key,RESULTS/arm/key,build[field])
            for key,h in build["source"].items():
                body=z.read(h+"/"+key)
                assert hashlib.sha256(body).hexdigest()==h
                dst=WORK/"build"/arm/"src"/key
                if not dst.exists():write(dst,body)
                assert sha(dst)==h
    for key,v in prior["assets"].items():keep(old/"assets"/key,WORK/"assets"/key,v["sha256"])
    for key in ["models.json","world.json","shifts.json","siting16.json"]+[
           q.relative_to(root).as_posix() for folder in ("catalogues","envelope16") for q in (root/folder).glob("*.json")]:
        keep(root/key,RESULTS/key,sha(root/key))
    save_json(RESULTS/"predecessor16.json",dict(source=prior["commit"],archive=prior["archive"],
               manifest=sha(root/"SOURCES.json"),disc=prior["disc"],renamed={k:"pre_"+k for k in prior["release"]}))
    print("Imported",len(prior["builds"]),"programs",flush=True)


if __name__=="__main__":import_research()
