"""Build against the exact stage 11 headers, private input bytes and fixed SDK."""
from lab12 import *
import subprocess
import build11 as prior
from anchors11 import anchors
from build8 import layout,native
from zipfile import ZipFile

# stage 11 measured source bytes by hash, not the most recent report checkout
def source_files():
    record=load(PREV/"results/live/build.json")
    with ZipFile(PREV/"results/source.zip") as archive:
        files={}
        for name,checksum in record["source"].items():
            if name in ("config.hpp","build11.py","anchors11.py"):
                continue
            data=(D.parent/record["sourcePaths"][name]).read_bytes()
            if hashlib.sha256(data).hexdigest()!=checksum:
                data=archive.read(f"{checksum}/{name}")
            assert hashlib.sha256(data).hexdigest()==checksum,name
            files[name]=data
    return files

def build(arm,links,logger,render,probe):
    dest=WORK/"builds"/arm
    folder=WORK/"build"/arm
    assert not dest.exists() and not folder.exists(),arm
    src=folder/"src"
    (src/"ee").mkdir(parents=True)
    files=source_files()
    for name in ("game.cpp","pilot.hpp","surface.hpp","fence12.hpp"):
        files[name]=(D/name).read_bytes()
    base=load(PREV/"results/live/build.json")
    flags=799 | (32 if probe else 0)
    pre=base["preamble"].replace("H7_LOG 1",f"H7_LOG {logger}").replace("H9_RENDER 1",f"H9_RENDER {render}").replace("H10_FLAGS 799",f"H10_FLAGS {flags}")
    pre+=f"#define H12_LINKS {links}\n#define H12_FENCE {probe}\n"
    files["config.hpp"]=pre.encode()+(prior.OLD/"config.hpp").read_bytes()
    for name,data in files.items():(src/name).write_bytes(data)
    shutil.copyfile(src/"game.cpp",src/"h5.cpp")
    media=Path(os.environ["H9_MEDIA"])
    data=(prior.OLD/"media/base.f32").read_bytes()+bytes(60)
    if render:data+=(media/"scene.bin").read_bytes()+anchors(media,False)
    (src/"ee/replay.bin").write_bytes(data)
    assert hashlib.sha256(data).hexdigest()==load(PREV/"results"/("live" if render else "terrain")/"build.json")["input"]
    native.D=src
    native.SOURCES=sorted(files)
    dest.mkdir(parents=True)
    rec=native.build(folder,12,3,int(logger==2),dest/"H6.elf")
    rec.update(variant=16179,opt=15,policy=10,logger=logger,render=render,preamble=pre,options=flags,
        objects=16,entry=3,links=links,fence=probe,anchors=base["anchors"] if render else None,scene=base["scene"] if render else None,
        revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=D,text=True).strip())
    save(dest/"build.json",rec)
    save(dest/"map.json",layout(folder))
    lab.keep(arm)

if __name__=="__main__":
    for job in sys.argv[1:]:
        arm,*options=job.split(":")
        build(arm,*map(int,options))
