"""Build H2 23b at a short fresh path. A and H differ only at the library link."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess as sp
import sys
import zipfile

from oxide23b import BENCH, PIN, audit, hybrid, read_archive, require

HERE = Path(__file__).resolve().parent
BASE = "ea6d1ef69f60e6f3095f3c692fb4cdab0e436b16"
NAME = "TyraX_H2_23b_Lark_PLAY-Q"
DEFAULT = "A"
WATCH = ["graph_wait_vsync"] + [
    f"_ZN4Tyra21StaPipQBufferRenderer4{op}EPNS_13StaPipQBufferE" for op in ("cull","clip")]


def inputs(args):
    def folder(n):
        return args.project/f"Etap{n}"/("Wydanie_Kamera" if n==20 else "Wydanie")
    roots = [folder(i) for i in range(18,23)]
    sys.path[:0] = [str(args.lark)]+[str(r/"src") for r in reversed(roots[1:])]
    import build19, build20, build21, build22, build23
    args.bank = args.lark/"bank"
    args.old_look = args.blocking = False
    args.trace = args.compare
    args.merlin = roots[-1]/build23.DISC
    args.kit = args.kit or build19.bundle(roots[0],args.work)
    mode = "canopy18" if args.trace else "play18"
    stage = args.prepared or args.work
    src = stage/"src"
    with zipfile.ZipFile(roots[0]/"surowe/programy18.zip") as ar:
        cfg = json.loads(ar.read(f"builds/{mode}/build.json"))
        require(cfg["logger"]==int(args.trace) and cfg["validation"]==0 and
                cfg["settings18"]["MODE"]==20 and (args.trace or cfg["queued17"]),
                "Wrong parent settings")
        if not args.prepared:
            src.mkdir()
            prefix = f"build/{mode}/"
            for name in ar.namelist():
                if name.startswith(prefix+"src/") and name.endswith((".cpp",".hpp",".inc")) and not name.endswith("game.cpp"):
                    (src/Path(name).name).write_bytes(ar.read(name))
            for name in ("input.bin","library.bin","material.bin","peaks.bin"):
                (stage/name).write_bytes(ar.read(prefix+name))
    if not args.prepared:
        # Same source layers as 23a. No intermediate game compilation or page conversion.
        build19.overlay(src,args.trace)
        shutil.copyfile(roots[1]/"wejscie/wild.bin",stage/"wild.bin")
        for name in ("talon19.hpp","wildlife19.inc","panel19.inc","birds19.inc"):
            shutil.copyfile(roots[1]/"src"/name,src/name)
        for name in ("flight20.hpp","rider20.inc","instrument20.inc")+(("probe20.inc",) if args.trace else ()):
            shutil.copyfile(roots[2]/"src"/name,src/name)
        build20.overlay(src,args.trace,build19)
        build21.changes(src,build19.patch)
        def root_grid(dest):
            with args.merlin.open("rb") as f:
                f.seek(build23.LEAD*2048+2400960)
                data=f.read(786856)
            require(len(data)==786856 and data[33344:33352]==b"HVL6\x01\0\0\0","Wrong Merlin payload")
            dest.write_bytes(data)
        build22.root_grid=root_grid
        build22.changes(src,build19.patch,51)
        build23.sources(args,src,build19.patch)
    for name,snippet in (("residency.hpp","cross23a.inc"),("flight20.hpp","look23a.inc")):
        require((args.lark/snippet).read_text("utf-8").strip() in (src/name).read_text("utf-8"),
                "23a changes missing: "+name)
    require(f"#define H7_LOG {int(args.trace)}" in (src/"config.hpp").read_text(),
            "Use the diagnostic staging area for --compare")
    return cfg,stage,src


def instrument(main,work):
    # Reuse the unused validation columns of route 29. Do not grow the in-memory trace.
    import build19
    text=main.read_text("utf-8")
    for before, after in (
        ('#include "adapter.hpp"', '#include "adapter.hpp"\n#include "counters23b.hpp"'),
        ("U first=stamp(),step=", "h23b::f={};\n        U first=stamp(),step="),
        ("U flip=stamp(),interval=flip-lastFlip;lastFlip=flip;",
         "U flip=stamp(),interval=flip-lastFlip;lastFlip=flip;\n        if(!k)h23b::layout();"),
        ("U sceneEnd=stamp(),packets=calls,qwords=commands,wait=insideWait,unknown=zeroSize;",
         "U sceneEnd=stamp();"),
        ("-seq,packets,qwords,wait,unknown,", """-seq,h23b::f.sync,
            h23b::f.cull[0]|(h23b::f.cull[1]<<16),h23b::f.clip[0]|(h23b::f.clip[1]<<16),
            h23b::f.near|(h23b::f.waits<<16),"""),
        ("cleared-drained,requested-cleared,aligned-requested,Tyra::Vif1Queue::busy()",
         "h23b::f.cullVertices,h23b::f.clipVertices,h23b::f.signature,Tyra::Vif1Queue::busy()"),
        ("if(capture&&(photos>1000?k%(photos-1000)==0:i>=0&&i%photos==0))photograph(k);",
         "if(capture&&hunt19::test.tick>=0&&U(hunt19::test.tick)%photos==0)photograph(k);")):
        text=build19.patch(text,before,after)
    dst=work/"trace.cpp"
    dst.write_text(text,"utf-8",newline="\n")
    return dst


def build(args):
    args.work.mkdir(exist_ok=False,parents=True)
    b,stage,src=inputs(args)
    import build23
    sdk=args.kit/"tools/ps2dev"
    tools=sdk/"ee/bin"
    tyra=args.kit/"kit/large-maps-4/kit"
    env=dict(os.environ,PS2DEV=str(sdk),PS2SDK=str(sdk/"ps2sdk"),
             PATH=os.pathsep.join([str(args.kit/"tools/ee-runtime"),str(tools),os.environ["PATH"]]))
    def run(name,*options,cwd=stage):
        cmd=[tools/("mips64r5900el-ps2-elf-"+name+".exe"),*options]
        return sp.run(cmd,cwd=cwd,env=env,stdout=sp.PIPE,check=True).stdout
    run.work=args.work
    main=src/"h5.cpp"
    if args.trace:
        main=instrument(main,args.work)
    paths=[tyra/"inc",*(sdk/"ps2sdk"/d for d in ("ee/include","common/include","ports/include")),stage,src]
    if args.trace:
        paths.append(HERE)
    flags=b["flags"][:8]+["-I"+d.as_posix() for d in paths]+b["flags"][14:17]
    prefixes=[(stage,"Kestrel"),(args.kit,"Kit")]
    if args.trace:
        if stage != args.work:
            prefixes.append((args.work,"H2"))
        prefixes.append((HERE,"Probe"))
    for root,label in prefixes:
        for style in (str(root),root.as_posix()):
            flags.append("-fmacro-prefix-map="+style+"="+label)
    flags+=["-DH19_TRACE="+str(int(args.trace))]
    link=[b["link"][0],"-T"+(sdk/"ps2sdk/ee/startup/linkfile").as_posix(),
          "-L"+(sdk/"ps2sdk/ee/lib").as_posix(),"-L"+(sdk/"ps2sdk/ports/lib").as_posix(),
          "-O3","-Wl,-zmax-page-size=128"]
    if args.trace:
        link+=["-Wl,--wrap="+sym for sym in WATCH]
    original=tyra/"libtyra.a"
    base=read_archive(run,original)
    arms="AH" if args.compare else args.variant
    if "H" in arms:
        with zipfile.ZipFile(args.bench) as z:
            args.bench_doc=z.read("ODTWORZENIE.md").decode("utf-8")
        args.oxide=args.oxide or args.project/"Oxide23/oxide"
        lib,h=hybrid(args,run,original,args.work,base)
    obj=args.work/"game.o"
    run("g++",*flags,"-c",main,"-o",obj)
    reference=args.reference
    for arm in arms:
        folder=args.work/arm if args.compare else args.work
        folder.mkdir(exist_ok=True)
        elf=folder/(NAME+".elf")
        sym=folder/"game.sym"
        library=lib if arm=="H" else original
        # Same linker command, with the selected archive in place of -ltyra.
        require(b["link"][8]=="-ltyra","Unexpected link order")
        run("g++",obj,*link,library,*b["link"][9:],"-o",sym)
        run("strip","--strip-all",sym,"-o",elf)
        result=audit(run,sym,elf,h if arm=="H" else base,arm,base,reference)
        result.update(base=BASE,oxide=PIN if arm=="H" else None,trace=args.trace)
        (folder/"build23b.json").write_text(json.dumps(result,indent=2)+"\n")
        print(result,flush=True)
        if arm=="A":
            reference=elf
    if args.dvd:
        air=args.bank/"AIR.BIN"
        require(f"BankBytes={air.stat().st_size};" in (args.bank/"bank23.hpp").read_text(),
                "Wrong SPU2 bank")
        build23.master(args.merlin,elf,air)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    path=lambda s:Path(s).resolve()
    parser.add_argument("project",type=path)
    parser.add_argument("work",type=path)
    parser.add_argument("--kit",type=path)
    parser.add_argument("--lark",type=path,default=HERE.parent/"large-maps-23")
    parser.add_argument("--bench",type=path)
    parser.add_argument("--oxide",type=path,help="Pinned Oxide-VCL checkout with target/release")
    parser.add_argument("--dvp-as",default=shutil.which("dvp-as") or "dvp-as")
    parser.add_argument("--objects",type=path,help="Reuse the four assembled objects, validated against the benchmark")
    parser.add_argument("--reference",type=path,help="Compare the rest of VU1 against this original 23a ELF")
    parser.add_argument("--prepared",type=path,help="Reuse an existing 23a diagnostic source stage in --compare")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--compare",action="store_true",help="One instrumented game.o linked with both libraries")
    group.add_argument("--variant",choices=("A","H"),default=DEFAULT)
    parser.add_argument("--dvd",action="store_true")
    args=parser.parse_args()
    if args.compare and args.dvd or args.prepared and not args.compare:
        parser.error("Use --prepared only with --compare and --dvd only for retail")
    args.bench=args.bench or args.project/"Oxide23"/BENCH
    build(args)
