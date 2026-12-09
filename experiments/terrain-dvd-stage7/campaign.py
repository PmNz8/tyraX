"""Build, verify and run the Stage 7 manifest serially. Reuse checked boot receipts."""
import argparse
import importlib.util
import inspect
import os
from pathlib import Path
import sys
import time

from compose7 import HERE, materialize, once, portable
import run as s6

BASE = "a4d4b8598298a5d17ee71ec88640c18172d9ee13"
ROUTES = dict(T1=(9780,0), T2=(2400,40), T320=(1500,20), T340=(1500,40), circuit=(10980,77),
              T9=(2400,40), central=(1700,0), legacy=(1984,0), cold=(1210,0), freeze=(1196,0),
              quick=(240,0), dwell=(2160,78))


def build(run, arm, probes):
    run.toolchain()
    assert portable.sha(run.library) == s6.QUIET
    overlay, identity = materialize(run, arm, probes)
    assert identity["controlELF"] == s6.CONTROLS["S5"]
    os.environ["PATH"] = os.environ["TYRAX_EE_RUNTIME"] + os.pathsep + os.environ["PATH"]
    library = run.library
    if probes or arm.startswith("R"):
        from renderer import instrument
        library = instrument(run, arm, probes)
    digest = portable.sha(library)
    dest = run.w / ("s7-build-" + overlay.name + "-" + digest[:12])
    portable.preserve_partial(dest)
    if not (dest / "manifest.json").is_file():
        spec = importlib.util.spec_from_file_location("builder", run.kit / "buildkit/build_q.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.STOCK = digest
        code = once(inspect.getsource(mod.build), "        run([gcc,*link],fixture)\n        shutil.copyfile(project_out",
                    f'        run([gcc,"-Wl,--wrap={s6.FLIP}",*link],fixture)\n        shutil.copyfile(project_out')
        code = once(code, "run([gcc,*inc,*cmd],fixture)", 'run([gcc,"-fno-access-control",*inc,*cmd],fixture)')
        exec(compile(code, "stage7_link", "exec"), mod.__dict__)
        for module in ("original_overlay", "disc_guard", "flight_controls"):
            sys.modules.pop(module, None)
        mod.build(argparse.Namespace(repo=portable.REPO, project="s2", src=overlay, library=library,
                                     out=dest, ps2dev=run.sdk, unguarded_disc_control=False, prove_base=False))
    manifest = portable.read(dest / "manifest.json")
    elf = dest / "bin/t2m.elf"
    link, = [c for c in manifest["commands"] if "-ltyra" in c]
    assert "-L" + library.parent.as_posix() in link and manifest["stock_library_sha256"] == digest
    assert portable.sha(elf) == manifest["elf_sha256"] and portable.sha(elf.with_suffix(".elf.sym")) == manifest["symbols_sha256"]
    identity.update(base=BASE, arm=arm, build=dest.name, quiet=s6.QUIET, linked=digest, archive=library.parent.name,
                    elf=portable.sha(elf), kit=run.manifest["archiveSHA256"], pcsx2=run.manifest["pcsx2"])
    return elf, identity


def config(route, mode, fields):
    count, speed = ROUTES[route]
    flags = fields + 100*int(mode not in ("light","zero")) + 1000*int(mode=="resident") + 2000*int(route=="T9")
    flags += 20 if route=="freeze" else 30 if route in ("central","legacy") else 10
    return dict(name=route, frames=count, route=int(route!="central"), film=True, rich=flags, speed=speed,
                delay=5 if route=="T9" else 0, profile=9 if mode=="zero" else 0)


def boot(run, elf, identity, route, mode, fields, number):
    case = config(route, mode, fields)
    if "P" in identity["arm"]:
        case["long"]=sum(1<<(int(x)-1) for x in identity["arm"].removesuffix("X").split("P")[1])
    assert (route=="dwell")==identity["arm"].endswith("X")
    label = f"{identity['arm']}-{route}-{mode}-{fields}-{number}"
    dest = run.w / "runs" / label
    receipt = dest / "identity.json"
    bundle = dict(identity, case=case, boot=number, label=label)
    if receipt.exists() and portable.read(receipt) != bundle:
        raise ValueError(f"Boot ID already occupied: {dest}")
    portable.write(receipt, bundle)
    portable.write(dest / "plan.json", [case])
    print("boot", label, time.strftime("%H:%M:%S"), flush=True)
    path = dest / route
    if not (path / "guest/run.json").exists():
        run.cases(elf, dest / "plan.json", dest)
    record = portable.read(path / "guest/run.json")
    payload = path / "guest/payload.bin"
    assert record["passed"] and not record["hostfs"] and record["pine_entry"]["matches_elf"]
    assert record["image_sha256"] == portable.sha(path / "test.iso")
    assert record["embedded_elf"]["sha256"] == portable.sha(elf) and record["payload_sha256"] == portable.sha(payload)
    assert all(record["payloads"][f]["sha256"] == portable.sha(run.pack / f) for f in ("QINDEX.BIN","QGEOM.BIN"))
    print("verified",label,record["mailbox_words"],time.strftime("%H:%M:%S"),flush=True)


def main(args):
    if args.work.resolve().is_relative_to(portable.REPO):
        raise ValueError("Choose a work directory outside the checkout")
    run = portable.Experiment(args)
    run.prepare()
    if not args.build_only:
        run.emulator()
    cache = {}
    for case in args.cases:
        arm, route, mode, fields, number = case.split("-")
        key = arm, mode=="probe"
        if key not in cache:
            cache[key] = build(run, *key)
            print(cache[key][1],flush=True)
        if not args.build_only:
            boot(run,*cache[key],route,mode,int(fields),int(number))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    p.add_argument("cases",nargs="+")
    p.add_argument("--build-only",action="store_true")
    for name, env in (("cxx", "CXX"), ("ps2dev", "PS2DEV"), ("pcsx2", "TYRAX_PCSX2"),
                      ("ini", "TYRAX_PCSX2_INI"), ("nm", "NM"), ("zstd", "ZSTD_DLL"),
                      ("ee-runtime", "TYRAX_EE_RUNTIME")):
        p.add_argument("--" + name, type=Path, default=os.environ.get(env))
    main(p.parse_args())
