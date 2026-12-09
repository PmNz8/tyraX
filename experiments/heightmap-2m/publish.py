"""Archive guest evidence. Omit local command lines and isolate BIOS and SDK."""
from analyze import *
from run import MAIN
import zipfile,gzip
from PIL import ImageChops
w=Path(sys.argv[1]).resolve()
out=HERE/"results"
out.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_bytes())
def save(p,a):write(out/p,json.dumps(a,indent=2)+"\n")
summary=read(w/"summary.json")
assert summary["pooled"]["n"]==64488
save("summary.json",summary)
iso=w/"runs/H2/play/H2.iso"
assert sha(iso)==read(iso.parent/"guest/run.json")["image_sha256"]
(out/"H2-play.iso.gz").write_bytes(gzip.compress(iso.read_bytes(),mtime=0))
def profile(p):
    lines=p.read_text(encoding="utf-8-sig").splitlines()
    assert all(v in lines for v in ["HostFs = false","Renderer = 13","EnablePINE = true","VsyncEnable = false"])
    return [l for l in lines if ":\\" not in l and not l.startswith("PINESlot =")]
ref=profile(w/"qrun/runs/B-quick-light-1-1/quick/guest/settings.ini")
manifest=dict(reference="11db1fc65fd18f7ae529dd27fbc3a1230e95a95a",height=read(HERE/"inputs/map.json"),
    world=dict(metres=1024,patchCells=8,levels=7,splitMetres=[48,80,144,288,576,1152],transition=[.65,1],frames=8,logical=384,banks=320),
    builds={k:read(w/k/"build.json") for k in ["H2-final","H2-R1","probe-build","object-build"]},
    profile=hashlib.sha256("\n".join(ref).encode()).hexdigest(),cases={},code={})
for f in [*HERE.glob("*.py"),HERE/"grid.cpp",*sorted((HERE/"runtime").glob("*"))]:
    if f.is_file():manifest["code"][f.relative_to(HERE).as_posix()]=hashlib.sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
labels="H2 probe R1 object small pressure H2near base scale10 scale16 scale22".split()
paths=[p for label in labels for p in (w/"runs"/label).glob("*") if p.is_dir()]
paths+=list((w/"qrun/runs").glob("*-quick-light-1-1/quick"))
with zipfile.ZipFile(out/"measurements.zip","w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    z.writestr("profile.ini","\n".join(ref))
    for p in sorted(paths):
        rec=read(p/"guest/run.json")
        assert rec["passed"] and not rec["hostfs"] and rec["pine_entry"]["matches_elf"]
        assert "-unlimited" in rec.pop("command") and profile(p/"guest/settings.ini")==ref,p
        rec.pop("reads",None)
        k=p.relative_to(w).as_posix()
        layout=next(p.glob("*.layout.json"))
        assert read(layout)["sha256"]==rec["image_sha256"]==sha(next(p.glob("*.iso")))
        if "payload_sha256" in rec:assert rec["payload_sha256"]==sha(p/"guest/payload.bin")
        manifest["cases"][k]={a:rec.get(a) for a in ["embedded_elf","image_sha256","pcsx2_sha256","payload_sha256"]}
        z.writestr(k+"/guest/run.json",json.dumps(rec,indent=2))
        for f in [*p.glob("*.CFG"),*p.glob("*.json"),*p.glob("*.png"),p/"guest/payload.bin"]:
            if f.exists() and f.name!="invocation.json":z.write(f,f.relative_to(w).as_posix())
    assert all("runs/H2/"+n in manifest["cases"] for n in MAIN)
    for k in manifest["builds"]:z.write(w/k/"build.json",k+"/build.json")
for key in ["central/depth-1092","legacy/depth-1188","central/gs-1088"]:
    (out/(key.split("/")[-1]+".png")).write_bytes((w/"runs/H2"/(key+".png")).read_bytes())
obj=w/"runs/object/central/gs-1088.png"
(out/"object-1088.png").write_bytes(obj.read_bytes())
manifest["objectDifference"]=ImageChops.difference(Image.open(obj),Image.open(out/"gs-1088.png")).getbbox()
assert manifest["objectDifference"]
save("manifest.json",manifest)
write(out/"SHA256SUMS","".join(sha(f)+"  "+f.name+"\n" for f in sorted(out.iterdir()) if f.name!="SHA256SUMS"))
print(len(paths),[(f.name,f.stat().st_size) for f in out.iterdir()])
