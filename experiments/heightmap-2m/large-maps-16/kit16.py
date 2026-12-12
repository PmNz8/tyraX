"""Make a private, content-addressed rebuild kit. The two large map files stay external."""
import shutil
import zipfile
import sys
import hashlib
from paths16 import *

KIT=OUT/"odtworzenie.zip"
ARCHIVE=MAP.parent/"Etap16"


def prepare(target):
    idx=read_json(RESULTS/"SOURCES.json")
    files={}
    def add(key,p,expected=None):
        assert p.is_file() and not p.is_symlink() and ".." not in Path(key).parts
        assert p.suffix.lower() not in (".rom",".bios",".mcd",".ps2",".iso")
        assert "bios" not in p.name.lower() or p.suffix.lower() in (".h",".hpp",".c",".cpp",".md",".txt",".py")
        if expected:assert sha(p)==expected
        files[key]=p
    def add_tree(prefix,base):
        assert base.is_dir()
        for p in sorted(base.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".tmp",".pyc"):
                add(prefix+"/"+p.relative_to(base).as_posix(),p)

    # Reuse the authenticated SDK headers, pre-linked Tyra and VU library, DVD writer,
    # exact observer DLLs, base grid and private scene. Supply the actual replay scripts.
    previous=read_json(GATE/"kit/PACKAGE.json")
    for key,h in previous["files"].items():add("kit/"+key,GATE/"kit"/key,h)
    for stage in range(10,16):
        repo=D.parent/f"large-maps-{stage}"
        for f in repo.glob("*"):
            if f.suffix in (".py",".hpp",".inc",".json",".md") and f.is_file():add(f"kit/{repo.name}/"+f.name,f)
    parent=PARENT/"results"
    base=read_json(parent/"SOURCES.json")
    for s in ("SOURCES.json","source.zip","pin15.json","rebuild15.json"):
        add("kit/large-maps-15/results/"+s,parent/s)
    for arm in base["builds"]:
        for s in ("build.json","map.json"):add(f"kit/large-maps-15/results/{arm}/{s}",parent/arm/s)
    stage="kit/large-maps-16/"
    for p in sorted(D.glob("*")):
        if p.is_file() and p.suffix in (".py",".cpp",".hpp",".inc",".ps1",".md"):add(stage+p.name,p)
    for arm in idx["builds"]:
        for name in ("build.json","map.json"):add(stage+f"results/{arm}/{name}",RESULTS/arm/name)
    for p in ("SOURCES.json","source.zip","dvd16.json","world.json","models.json","siting16.json",
              "foundation16.json","returnChecks16.json","predecessor16.json","shifts.json"):
        add(stage+"results/"+p,RESULTS/p)
    add_tree(stage+"results/catalogues",RESULTS/"catalogues")
    add_tree(stage+"results/envelope16",RESULTS/"envelope16")
    add(stage+"results/gate.json",GATE/"gate.json")
    for key,r in idx["assets"].items():add("assets/"+key,WORK/"assets"/key,r["sha256"])
    for key,r in read_json(RESULTS/"models.json")["sources"].items():
        add("models/"+key,MODELS/key,r["sha256"])
    add("models/README.md",MODELS/"README.md")
    sdk=Path(os.environ["PS2DEV"])
    for rel in ("ee/bin","ee/include","ee/lib","ee/libexec","ee/mips64r5900el-ps2-elf",
                "ps2sdk/common/include","ps2sdk/ee/include","ps2sdk/ee/lib","ps2sdk/ee/startup","ps2sdk/ports/include"):
        add_tree("tools/ps2dev/"+rel,sdk/rel)
    for name in ("LICENSE","ID","ports/lib/libpng.a","ports/lib/libz.a"):
        add("tools/ps2dev/ps2sdk/"+name,sdk/"ps2sdk"/name)
    add_tree("tools/ee-runtime",Path(os.environ["TYRAX_EE_RUNTIME"]))
    add_tree("tools/py",MAP/"py")
    for s in ("minC","C16","CX"):
        add("elf/"+s+".elf",WORK/"builds"/s/"H6.elf",idx["builds"][s]["elf"])
    # The BIOS is explicitly external. No emulator data directories enter this list.
    # This is the verified, standalone baseline configuration required for
    # qualification. Rebuilding the kit must not depend on a pilot emulator run.
    profile=read_json(GATE/"replay/results/minB/disc/run.json")
    assert profile["profile"]==idx["profile"] and not profile["hostfs"] and not profile["pine"]
    records={}
    assert not target.exists(),target
    target.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(target,"x") as archive:
        def put(name,data):
            info=zipfile.ZipInfo(name)
            info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,data,compresslevel=3)
        for key,p in sorted(files.items()):
            v=p.read_bytes()
            put(key,v)
            records[key]=dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest())
        package=dict(archive=idx["archive"],release=idx["commit"],files=records,
              external={k:idx["inputs"][k] for k in ("master","pages")},
              emulation={k:profile[k] for k in ("application","bios","profile","speed","cpu","gs")},
              hostCompiler=sha(Path(shutil.which("g++"))),dependencies=idx["dependencies"])
        put("PACKAGE16.json",(json.dumps(package,indent=2,sort_keys=True)+"\n").encode())
    print("Private kit",len(files),target.stat().st_size,sha(target),flush=True)


def extract(path,dest):
    assert not dest.exists(),dest
    dest=dest.resolve()
    with zipfile.ZipFile(path) as z:
        pkg=read_json_zip(z,"PACKAGE16.json")
        assert set(z.namelist())==set(pkg["files"])|{"PACKAGE16.json"}
        assert len(z.namelist())==len(pkg["files"])+1
        for key,r in pkg["files"].items():
            p=(dest/key).resolve()
            assert p.is_relative_to(dest)
            data=z.read(key)
            assert len(data)==r["bytes"] and hashlib.sha256(data).hexdigest()==r["sha256"]
            write(p,data)
        write(dest/"PACKAGE16.json",z.read("PACKAGE16.json"))
    print("Extracted",dest,len(pkg["files"]),flush=True)


def read_json_zip(z,name):
    return json.loads(z.read(name))


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job=="pack":prepare(KIT)
        elif job.startswith("unpack="):extract(KIT,Path(job[7:]))
        else:raise KeyError(job)
