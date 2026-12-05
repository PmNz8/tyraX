"""Build the ordinary flight disc and exercise both presentation settings through the native pad."""
import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path

def main(a):
    s=a.stage1.resolve();exp=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(s/"disc"))
    import build_disc
    a.out.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy();env["TYRAX_WINDOW_PAD_DIR"]=str(s/"controls")
    cfg=a.out/"QTEST.CFG"
    # No STAGE2.CFG: the player owns the camera and no per-frame recorder is allocated.
    cfg.write_text("0 15000 2000 0 0 0 0 0 0 0 -1 1 0 1 0\n",encoding="ascii")
    writer=build_disc.compile_writer(a.repo,a.out);build_disc.compile_writer=lambda *args:writer
    for mode in ("paced","unpaced"):
        dst=a.out/mode;dst.mkdir(exist_ok=True)
        env["TYRAX_FLIGHT_UNPACED"]=str(int(mode=="unpaced"));build=dst/"build"
        if not (build/"manifest.json").is_file():subprocess.run(list(map(str,[
            sys.executable,"-B",exp/"quiet/build_fixture.py","--kit",s,"--repo",a.repo,
            "--library",a.lib,"--project","s2final","--src",a.overlay,"--out",build])),env=env,check=True)
        elf=build/"bin/t2m.elf"
        image=dst/"Skalna-Dolina-etap2.iso"
        opts=dict(repo=a.repo,elf=elf,assets=s/"reference_native/game/measured",index=a.pack/"QINDEX.BIN",
                  geometry=a.pack/"QGEOM.BIN",root_file=["QTEST.CFG="+str(cfg)])
        build_disc.build(argparse.Namespace(**opts,output=image))
        if mode=="paced":
            other=dst/"rebuild.iso";build_disc.build(argparse.Namespace(**opts,output=other))
            assert hashlib.sha256(other.read_bytes()).digest()==hashlib.sha256(image.read_bytes()).digest()
        cmd=[sys.executable,"-B",s/"disc/run_disc.py","--iso",image,"--out",dst/"guest",
             "--host-tools",s/"reference_native/repro","--cache",a.repo/"build-terrain-2m/emulator",
             "--verify-entry","--symbols",elf.with_suffix(".elf.sym"),"--control-test",exp/"stage2flight/calibrate.py",
             "--timeout","300"]
        if mode=="unpaced":cmd.append("--unlimited")
        (dst/"command.json").write_text(json.dumps(list(map(str,cmd)),indent=2))
        receipt_path=dst/"guest/run.json"
        if receipt_path.is_file() and not json.loads(receipt_path.read_text()).get("passed"):
            failed=next(dst/f"failed-guest-{i}" for i in range(1,100) if not (dst/f"failed-guest-{i}").exists())
            (dst/"guest").rename(failed)
        if not receipt_path.is_file():subprocess.run(list(map(str,cmd)),env=env,check=True)
        flight=json.loads((dst/"guest/controls/flight.json").read_text())
        receipt=json.loads((dst/"guest/run.json").read_text())
        assert flight["passed"] and flight["readCount"]>0 and flight["submits"]>0 and flight["CRC"]==0 and receipt["passed"]
        assert receipt["image_sha256"]==hashlib.sha256(image.read_bytes()).hexdigest()
        print(mode,receipt["image_sha256"],flight["readCount"],flight["submits"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("stage1","repo","overlay","lib","pack","out"):p.add_argument("--"+n,type=Path,required=True)
    main(p.parse_args())

