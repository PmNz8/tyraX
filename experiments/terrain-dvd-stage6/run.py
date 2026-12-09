"""Build a Stage 6 DVD guest and boot one isolated optical experiment."""
import argparse
import importlib.util
import inspect
import os
from pathlib import Path
import sys

from compose import HERE, materialize, once, portable

CONTROLS = {
    "S2b64": "905c9fe573e5f328a96d9935312604def5dd58fcac568743e9d260de68d958d0",
    "S4": "95a02003180f830334e8ab6b4529d48ccaf64575163fff8ebe1acb2c3b41abd3",
    "S5": "b40aa056cf4431660e44db036924616ca7032709aa49fc69d3dbbf035c177a82",
}
QUIET = "174ad1161ec8916a67acb0c53cf701702682f55198fb6e84f1268cc6fc7a78d3"
FLIP = "_ZN4Tyra14RendererCoreGS11flipBuffersEbb"


def build(run, arm, probes, light):
    run.toolchain()
    if portable.sha(run.library) != QUIET:
        raise ValueError("Wrong quiet library")
    overlay, identity = materialize(run, arm, probes, light)
    if identity["controlELF"] != CONTROLS[arm]:
        raise ValueError("Stage 5 control does not match the measured ELF")
    os.environ["PATH"] = os.environ["TYRAX_EE_RUNTIME"] + os.pathsep + os.environ["PATH"]
    library = run.library
    if probes:
        from instrument6 import instrument
        library = instrument(run)
    digest = portable.sha(library)
    label = overlay.name + "-" + digest[:12]
    dest = run.w / ("s6-build-" + label)
    portable.preserve_partial(dest)
    if not (dest / "manifest.json").is_file():
        spec = importlib.util.spec_from_file_location("builder", run.kit / "buildkit/build_q.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.STOCK = digest
        code = once(inspect.getsource(mod.build), "        run([gcc,*link],fixture)\n        shutil.copyfile(project_out",
                    f'        run([gcc,"-Wl,--wrap={FLIP}",*link],fixture)\n        shutil.copyfile(project_out')
        exec(compile(code, "stage6_link", "exec"), mod.__dict__)
        for module in ("original_overlay", "disc_guard", "flight_controls"):
            sys.modules.pop(module, None)
        mod.build(argparse.Namespace(repo=portable.REPO, project="s2", src=overlay, library=library,
                                     out=dest, ps2dev=run.sdk, unguarded_disc_control=False, prove_base=False))
    manifest = portable.read(dest / "manifest.json")
    elf = dest / "bin/t2m.elf"
    if (portable.sha(elf) != manifest["elf_sha256"] or manifest["stock_library_sha256"] != digest or
            portable.sha(elf.with_suffix(".elf.sym")) != manifest["symbols_sha256"]):
        raise ValueError("Build receipt mismatch")
    identity.update(arm=arm, build=dest.name, quiet=QUIET, linked=digest, elf=portable.sha(elf),
                    kit=run.manifest["archiveSHA256"], pcsx2=run.manifest["pcsx2"],
                    protocol=portable.sha(HERE / "protocol.md"))
    return elf, identity


def main(args):
    if args.work.resolve().is_relative_to(portable.REPO):
        raise ValueError("Use a workspace outside the checkout")
    run = portable.Experiment(args)
    run.prepare()
    if not args.build_only:
        run.emulator()
    for arm in args.arm:
        if args.light and (args.probes or args.test != "B1"):
            raise ValueError("Light control is only available for quiet B1")
        elf, identity = build(run, arm, args.probes, args.light)
        print(identity, flush=True)
        if args.build_only:
            continue
        for route in args.route:
            restart = route == "restart"
            ab = args.test
            if ab.startswith("A") and (restart or args.probes):
                raise ValueError("A uses the quiet legacy route")
            step = 1 if ab == "A2" else args.fields
            flags = {"A1": 0, "A2": 0, "B1": 10, "B2": 20}[ab] + step
            count = 1210 if ab.startswith("A") else (1080 if restart else 1188) + 8
            case = dict(name=route, frames=count, route=1, film=True, rich=flags, speed=40 if restart else 0)
            detail = "probe" if args.probes else "light" if args.light else "quiet"
            label = f"{ab}-{step}-{arm}-{route}-{detail}-{args.boot}"
            dest = run.w / "runs" / label
            receipt = dest / "identity.json"
            bundle = dict(identity, case=case, boot=args.boot, label=label)
            if receipt.exists() and portable.read(receipt) != bundle:
                raise ValueError(f"Boot ID already occupied: {dest}")
            portable.write(receipt, bundle)
            portable.write(dest / "plan.json", [case])
            run.cases(elf, dest / "plan.json", dest)
            record = portable.read(dest / route / "guest/run.json")
            payload = dest / route / "guest/payload.bin"
            if (record["hostfs"] or not record["passed"] or not record["pine_entry"]["matches_elf"] or
                    record["payload_sha256"] != portable.sha(payload)):
                raise ValueError(f"Unverified boot: {dest}")
            print(label, record["payload_sha256"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--arm", nargs="+", choices=CONTROLS, default=["S5"])
    p.add_argument("--test", choices=["A1", "A2", "B1", "B2"], default="A1")
    p.add_argument("--fields", type=int, choices=[2, 3], default=2)
    p.add_argument("--route", nargs="+", choices=["legacy", "restart"], default=["legacy"])
    p.add_argument("--probes", action="store_true")
    p.add_argument("--light", action="store_true")
    p.add_argument("--build-only", action="store_true")
    p.add_argument("--boot", type=int, default=1)
    for name, env in (("cxx", "CXX"), ("ps2dev", "PS2DEV"), ("pcsx2", "TYRAX_PCSX2"),
                      ("ini", "TYRAX_PCSX2_INI"), ("nm", "NM"), ("zstd", "ZSTD_DLL"),
                      ("ee-runtime", "TYRAX_EE_RUNTIME")):
        p.add_argument("--" + name, type=Path, default=os.environ.get(env))
    main(p.parse_args())
