"""Compose the selected regular overlay with the frozen Stage 1 cache observer."""
import argparse
import csv
import hashlib
import importlib.util
import inspect
import json
import os
from pathlib import Path
import shutil
import tempfile

def change(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f"Expected exactly one frozen anchor {old!r}, found {text.count(old)}")
    return text.replace(old,new)

def main(a):
    ee_runtime = os.environ.get("TYRAX_EE_RUNTIME")
    if ee_runtime:
        os.environ["PATH"] = ee_runtime + os.pathsep + os.environ.get("PATH", "")
    spec=importlib.util.spec_from_file_location("frozen",a.kit/"buildkit/build_q.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    quiet="174ad1161ec8916a67acb0c53cf701702682f55198fb6e84f1268cc6fc7a78d3"
    assert mod.sha(a.library)==quiet
    mod.STOCK=quiet
    code=inspect.getsource(mod.build)
    code=change(code,"run([gcc,*inc,*cmd],fixture)",'run([gcc,"-fno-access-control",*inc,*cmd],fixture)')
    wrap="_ZN4Tyra21StapipBagBBoxesCacher9getBBoxesEPKNS_4Vec4ERKjS5_S5_S5_"
    link="        run([gcc,*link],fixture)\n        shutil.copyfile(project_out"
    code=change(code,link,'        run([gcc,"-Wl,--wrap='+wrap+'",*link],fixture)\n        shutil.copyfile(project_out')
    exec(compile(code,"stage2_cache_builder","exec"),mod.__dict__)
    with tempfile.TemporaryDirectory(prefix="tx-regular-cache-") as tmp:
        dst=Path(tmp)/"overlay"
        shutil.copytree(a.src,dst,ignore=shutil.ignore_patterns("__pycache__"))
        (dst/"overlay.py").rename(dst/"original_overlay.py")
        shutil.copyfile(Path(__file__).with_name("observer_overlay.py"),dst/"overlay.py")
        header=(dst/"qdvd_stats.hpp").read_text()
        header=change(header,"inline void startLog(Word count) {","inline void startLog(Word count) {\n  return; // Dedicated sparse RAM observer owns its own frame storage.")
        header=change(header,"new(std::nothrow) Row[n]","new(std::nothrow) Row[1]")
        if a.pace_loop:
            header=change(header,"const unsigned advance=frame<120 ? 0 : std::min(frame-120,1200u);",
                          "const unsigned advance=frame<120 ? 0 : std::min(frame-120,46080u/unsigned(pacedSpeed));")
            header=change(header,"std::fmod(path,1280.0)","std::fmod(path,384.0)")
            header=change(header,"float(leg<=640 ? leg : 1280-leg)","float(leg<=192 ? leg : 384-leg)")
            header=change(header,"leg<640 ? 1.f : -1.f","leg<192 ? 1.f : -1.f")
        (dst/"qdvd_stats.hpp").write_text(header)
        cache=(a.kit/"ram/repro/qcache.hpp").read_text()
        anchor=a.kit/"ram/inputs/A-memory-cycle-anchors.csv"
        exact={int(row["frame"]) for row in csv.DictReader(anchor.open())}
        extra="freeEE freeGS stage cycle lap surface records packages live retired inputBytes ready queue held".split()
        from arena_fields import FIELDS as arena
        extra+=arena
        cache=change(cache,"inline void start(StaPipCore& core,U frame,U limit) {",'extern "C" void qcache_sample_arena(unsigned* fields);\ninline void start(StaPipCore& core,U frame,U limit) {')
        store=dst/"regular_store.hpp"
        regular=change(store.read_text(),"inline bool stripMode=false;","inline unsigned observerEvictions=0,observerRefusals=0;\ninline bool stripMode=false;")
        regular=change(regular,"if(oldest<0)return -1;","if(oldest<0){++observerRefusals;return -1;}")
        regular=change(regular,"release(oldest); empty=oldest;","++observerEvictions; release(oldest); empty=oldest;")
        store.write_text(regular)
        shutil.copyfile(Path(__file__).with_name("arena.inc"),dst/"arena.inc")
        cache=change(cache,"U crossingSlots, crossingBounds",f"U {', '.join(extra)};\n  U crossingSlots, crossingBounds")
        original="inline void start(StaPipCore& core,U frame,U limit) {"
        select=" || ".join(f"frame=={f}u" for f in sorted(exact|set(range(1185,1194))|set(range(1977,1986))))
        cache=change(cache,original,"inline bool sample(U frame,U limit) { return limit<=256||frame%32==0||frame==1||frame+1==limit||"+select+"; }\n"+original+"\n  if (!sample(frame,limit)) return;")
        cache=change(cache,"const U bytes=sizeof(Header)+sizeof(Row)*limit;", "U selected=0; for(U fi=0;fi<limit;++fi)selected+=sample(fi,limit);\n    const U bytes=sizeof(Header)+sizeof(Row)*selected;")
        cache=change(cache,"0x31434351,0,sizeof(Row),limit,bytes","0x33434351,0,sizeof(Row),selected,bytes")
        cache=change(cache,"inline void finish(StaPipCore& c,U frame,U limit,U clockLoop) {","template<class Engine> inline void finish(StaPipCore& c,U frame,U limit,U clockLoop, Engine* engine) {")
        cache=change(cache,"r.effectiveTris=qdvd_game::current.records/3;",'''const auto& current=qdvd_game::current;
  const auto& clock=terrain_stage2::row;
  r.freeEE=static_cast<U>(engine->info.getAvailableRAM()*1048576.0f);
  r.freeGS=static_cast<U>(engine->renderer.core.gs.vram.getFreeSpaceInMB()*1048576.0f);
  r.stage=clock.stage; r.cycle=clock.cycle; r.lap=clock.lap;
  r.surface=clock.submitted[0];r.records=current.records;r.packages=clock.submitted[1];
  r.live=current.liveBytes;r.retired=current.retiredBytes;r.inputBytes=current.usedBytes;
  r.ready=current.ready;r.queue=current.queue;r.held=current.retiring;
  unsigned arena[16]={};
  qcache_sample_arena(arena);
  std::memcpy(&r.activeBytes,arena,sizeof(arena));
  r.effectiveTris=r.surface;''')
        cache=change(cache,"if(frame!=output->rows || frame>=output->capacity)","if(output->rows>=output->capacity)")
        cache=change(cache,"reinterpret_cast<Row*>(output+1)[frame]=r;","reinterpret_cast<Row*>(output+1)[output->rows]=r;")
        (dst/"qcache.hpp").write_text(cache)
        a.src=dst
        a.prove_base=False;a.unguarded_disc_control=False;a.project="s2"
        mod.build(a)
        manifest=a.out/"manifest.json"
        build=json.loads(manifest.read_text())
        build["quiet_library_sha256"]=build.pop("stock_library_sha256")
        build["analyzedExtraFields"]=extra
        manifest.write_text(json.dumps(build,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["kit","src","repo","library","out"]:p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--ps2dev",type=Path,default=Path(os.environ.get("PS2DEV") or Path(os.environ["LOCALAPPDATA"])/"tyra-editor/toolchain/ps2dev"))
    p.add_argument("--pace-loop",action="store_true",help="Repeat four 192-m legs before holding; only the additional 20/40 m/s memory replay uses this fixture.")
    main(p.parse_args())
