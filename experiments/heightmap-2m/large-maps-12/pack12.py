"""Publish small measurements and make the private handoff; videos, maps and BIOS stay external."""
from lab12 import *
import zipfile,argparse
from pathlib import PurePosixPath

TAG="TyraX_H2_duze_mapy_etap12"
def deliver():
    disc=load(WORK/"candidate.json");elf=load(RESULTS/"play/build.json")["elf"]
    assert disc["files"]["TYRAX.ELF"]["sha256"]==elf
    for source,suffix,expected in [(WORK/"candidate.iso","_DVD.iso",disc["sha256"]),
            (WORK/"builds/play/H6.elf","_PLAY.elf",elf)]:
        target=ROOT/(TAG+suffix)
        if not target.exists():shutil.copyfile(source,target)
        assert digest(target)==expected
        target.with_suffix(target.suffix+".sha256").write_text(f"{expected}  {target.name}\n",encoding="ascii")
    meta=ROOT/(TAG+"_DVD.json")
    if not meta.exists():shutil.copyfile(WORK/"candidate.json",meta)
    assert load(meta)==disc

SAMPLES={"A":{"speed40-1_10_1_3","long40-1_10_1_3","reserve_10_0_0","blind_10_1_3"},
    "B":{"speed20-1_10_1_3","speed40-1_10_1_3","long20-1_10_1_3","long40-1_10_1_3",
         "reserve_10_0_0","pivot_10_1_3","blind_10_1_3","start_10_1_3","border-q_10_1_3",
         "relocate_10_1_3","keyboard-mapped_10_1_3","revisit_10_1_3"},
    "sourceA":{"border-q_10_1_3"},"proof":{"border_10_1_3"},"probeB":{"journey_10_1_3"}}
def public():
    dst=D/"results";dst.mkdir(exist_ok=True)
    inventories={}
    small={"audit","contexts","observer","entry","placement","camera","motion","common","fences","interactive-disc"}
    for f in sorted(RESULTS.rglob("*")):
        if not f.is_file():continue
        rel=f.relative_to(RESULTS);parts=rel.parts
        if parts[0] in ("quality","footprints"):continue
        include=len(parts)<=2 or parts[0] in small
        if len(parts)==3 and parts[0] not in small:
            arm,label,name=parts
            include=name!="H6.xyz.gz" and (name!="H6.bin.gz" or label in SAMPLES.get(arm,set()))
        if not include:continue
        to=dst/rel;to.parent.mkdir(parents=True,exist_ok=True)
        if not to.exists() or digest(to)!=digest(f):shutil.copyfile(f,to)
        inventories[rel.as_posix()]=digest(to)
    return inventories

def runtime_members(add):
    # Inherit audited portable sources, host validators, SDK includes and pinned Tyra archive.
    parent=Path(os.environ.get("H11_RESTORE",ROOT/"LargeMap-11/fresh11-final"))
    for name in ("LICENSE","LICENSE-EXCEPTION.md"):
        add(name,parent/name)
    for p in sorted(parent.iterdir()):
        if not p.is_dir() or not (p.name.startswith("large-maps-") or p.name=="host"):continue
        for f in p.rglob("*"):
            if not f.is_file() or "__pycache__" in f.parts:continue
            local=f.relative_to(p).parts
            if "results" in local:
                keep={
                    "large-maps-9":{"results/assets.json","results/offline.json","results/live/speed40-1_2_1_3/run.json"},
                    "large-maps-10":{"results/live/speed40-1_10_1_3/run.json"},
                    "large-maps-11":{"results/live/build.json","results/terrain/build.json","results/source.zip","results/SOURCES.json",
                                      "results/pin.json","results/live/speed40-1_10_1_3/run.json"}}
                if "/".join(local) not in keep.get(p.name,set()):continue
            add(f.relative_to(parent).as_posix(),f)
    # References can be absent from an earlier small analysis extraction.
    for rel in ["large-maps-11/results/live/speed40-1_10_1_3/run.json",
                "large-maps-9/results/live/speed40-1_2_1_3/run.json"]:
        if not (parent/rel).is_file():add(rel,D.parent/rel)
    for name in ("scene.bin","anchor170.f32"):add("media/"+name,Path(os.environ["H9_MEDIA"])/name)

def kit(out):
    public()
    files={};digests={}
    def add(key,p):
        assert p.is_file() and key not in files,(key,p)
        files[key]=p
    runtime_members(add)
    for f in D.rglob("*"):
        if f.is_file() and "__pycache__" not in f.parts and f.name not in (".gitignore",".gitattributes"):
            add("large-maps-12/"+f.relative_to(D).as_posix(),f)
    witness=RESULTS/"proof/border_10_1_3/H6.xyz.gz"
    add("large-maps-12/results/proof/border_10_1_3/H6.xyz.gz",witness)
    pick=load(RESULTS/"release.json")
    add("release/TYRAX.ELF",ROOT/(TAG+"_PLAY.elf"))
    for suffix in ["_instrukcja.md","_RAPORT_PL.md","_DVD.json","_DVD.iso.sha256","_PLAY.elf.sha256"]:
        add(TAG+suffix,ROOT/(TAG+suffix))
    films=ROOT/(TAG+"_GS")
    for p in [films/"SHA256SUMS.txt",films/"wejscie-B--096.png",films/"zbocze-B-0184.png",films/"granica-B-0420.png"]:
        if p.exists():add("podglad/"+p.name,p)
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name,path in sorted(files.items()):
            data=path.read_bytes();digests[name]=hashlib.sha256(data).hexdigest()
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
        spec=dict(stage=12,selected=pick,files=digests)
        z.writestr(zipfile.ZipInfo("PACKAGE.json"),json.dumps(spec,indent=2).encode(),compress_type=zipfile.ZIP_DEFLATED)
    check(out)

def check(path):
    with zipfile.ZipFile(path) as z:
        manifest=json.loads(z.read("PACKAGE.json"))
        assert set(z.namelist())==set(manifest["files"])|{"PACKAGE.json"}
        for k,expected in manifest["files"].items():
            assert not PurePosixPath(k).is_absolute() and ".." not in PurePosixPath(k).parts
            with z.open(k) as f:assert hashlib.file_digest(f,"sha256").hexdigest()==expected,k
    print(len(manifest["files"]),"verified files",path.stat().st_size,"bytes",digest(path),flush=True)

if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="deliver":deliver()
    elif cmd=="public":public()
    elif cmd=="kit":kit(Path(sys.argv[2]))
    else:check(Path(sys.argv[2]))
