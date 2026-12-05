"""Assemble the Stage 2 quiet controls and compact receipts for the frozen reference."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def collect(a):
    quiet=a.work/"quiet"
    ref=a.work/"reference"
    out=a.out
    def cp(src,dest):
        path=out/dest; path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,path)
    subprocess.run([sys.executable,"-B",Path(__file__).with_name("summarize.py"),quiet/"runs",quiet/"summary.json"],check=True)
    data=json.loads((quiet/"summary.json").read_text())
    assert len(data)==10
    cp(quiet/"summary.json","summary.json")
    for run in sorted(data):
        for name in ["commands.log","STAGE2.CFG","QTEST.CFG","test.layout.json","guest/frames.csv.gz","guest/run.json","guest/emulog.txt","guest/pilot-summary.json","guest/settings.ini"]:
            cp(quiet/"runs"/run/name,Path("runs")/run/name)
    syms={}
    for name in ("base-measured-2","base-playable","Q4","Q-user4"):
        elf=a.stage1/"build-check"/name/"bin/t2m.elf"
        syms[name]={p.name:sha(p) for p in (elf,elf.with_suffix(".elf.sym"))}
    for arm in ("Q4-quiet","A-quiet"):
        for n in ("manifest.json","build.log","bin/t2m.elf","bin/t2m.elf.sym"):
            cp(quiet/arm/n,Path("builds")/arm/n)
    cp(quiet/"library/library.json","library/library.json")
    cp(quiet/"library/libtyra.a","library/libtyra.a")
    cp(ref/"verified-inputs.json","reference/verified-inputs.json")
    cp(a.kit/"diagnostics/printf/comparison.json","reference/output-only-control.json")
    cp(a.kit/"A/periodic-endFrame.json","reference/log-on-native-periodic.json")
    cp(a.kit/"A/summary.json","reference/log-on-native-summary.json")
    cp(a.kit/"study/results/summary.json","reference/log-on-Q4-summary.json")
    for n in ("1","2","3","central"):
        nat="central-unpaced-1" if n=="central" else f"legacy-unpaced-{n}"
        qu="central" if n=="central" else f"legacy-{n}"
        for f in ["emulog.txt","run.json","guest/s2-memory.csv","guest/s2.done"]:
            cp(a.kit/"A/runs"/nat/f,Path("reference/A-on")/nat/f)
        dst=out/"reference/A-on"/nat/"guest/s2-frames.bin.gz"
        with (a.kit/"A/runs"/nat/"guest/s2-frames.bin").open("rb") as f,gzip.open(dst,"wb") as w:shutil.copyfileobj(f,w)
        for f in ("guest/frames.csv.gz","guest/run.json","guest/emulog.txt","guest/pilot-summary.json"):
            cp(a.kit/"study/runs"/qu/f,Path("reference/Q4-on")/qu/f)
    (out/"reference/elf-symbols-sha256.json").write_text(json.dumps(syms,indent=2)+"\n")
    from old_binaries import pack
    archive=a.work/"reference/stage1-binaries.tar.xz"
    pack(a.stage1,out/"reference",archive)
    (out/"reference/stage1-binaries-receipt.json").write_text(json.dumps(dict(archive="stage1-binaries.tar.xz",bytes=archive.stat().st_size,sha256=sha(archive),members=8),indent=2)+"\n")
    for n in Path(__file__).parent.glob("*"):
        if n.is_file():cp(n,Path("repro")/n.name)
    diff=subprocess.check_output(["git","-C",str(a.work/"source"),"show","--format=","ce6e6e4c","--","vendor/tyra/engine/src/renderer/core/paths/path1/vif1_queue.cpp"])
    (out/"library/report-switch.patch").write_bytes(diff)
    on=json.loads((a.kit/"diagnostics/printf/comparison.json").read_text())
    rows=["# Native A and Q4 with the periodic VIF report disabled","",
          "All ten runs booted from a DVD image with HostFS disabled and verified the entry-point bytes against their embedded ELF. Each primary stores one lean timing row per frame in EE RAM, read via PINE after final drain. The table excludes startup frame 0. All rows and the frame-zero and final-drain observations are included in the run receipts.","",
          "| Arm and route | Frames | Loop p50 / p95 / p99 / p99.9 / max (ms) | >10 ms / on 120-frame cadence | endFrame p99 / max (ms) | DVD demand reads / bytes |",
          "|---|---:|---|---:|---|---|"]
    for name,v in sorted(data.items()):
        s=v["timingMs"]["clock_loop"];end=v["timingMs"]["clock_end"]
        rows.append(f"| {name} | {v['frames']} | "+ " / ".join(f"{s[k]:.3f}" for k in ("p50","p95","p99","p999","max"))+f" | {v['over10']} / {v['over10AtMultiple120']} | {end['p99']:.3f} / {end['max']:.3f} | {v['totalIOCalls']} / {v['demandReadBytes']:,} |")
    rows.extend(["","The same generated native scene, collision, original renderer library member layout and material remain in use. In the native control, the instrumentation-only QDR collector carries the native counters and the frozen route. The A physics/render translation unit is restored from the native fixture. Its strip stride counts recover effective surface triangles as 512, 128 and 32 triangles per drawn stride-1/2/4 tile. Q4 is the original E32 list and its real triangles equal submitted records divided by three.","",
        "| Legacy boot 1 reversal | Surface triangles | Records / bags | Loop / endFrame / select / prepare (ms) |", "|---|---:|---|---|"])
    for arm in ("A-quiet","Q4-quiet"):
        for f,v in data[arm+"-legacy-1"]["turn"].items():
            rows.append(f"| {arm} f{f} | {v['surfaceTriangles']:,} | {v['submittedRecords']:,} / {v['submittedBags']} | "+" / ".join(f"{v[k]:.3f}" for k in ("clock_loop","clock_end","q_select","q_prepare"))+" |")
    q=data["Q4-quiet-legacy-1"]
    periodic=[x for x in q["over10Frames"] if (x+1)%120==0]
    rows.extend(["",f"The original 2,010-frame Q4 stdout pilot had a {on['Q4-stdio']['clockMs']['max']:.3f} ms maximum, with {on['Q4-stdio']['over10On120']} spikes on its report cadence. The Stage 1 output-only control redirected its four messages and flush while preserving the original RAM statistic. Its maximum reached {on['Q4-buffered']['clockMs']['max']:.3f} ms. Disabling the complete report in the new Q4 pilot gave {data['Q4-quiet-pilot']['timingMs']['clock_loop']['max']:.3f} ms. The two interventions use independent optical runs. They do not isolate the RAM query as an additive timer.","",
        f"Full quiet Q4 legacy boot 1 crossed 10 ms at frames {q['over10Frames']}. The 120-frame correlation accounts for {len(periodic)}. The raw traces retain read completions, admitted changes, actual emitted bags and cut hashes. The 12 longest frames and both reversals have separate update, cull, selection, preparation, submit, endFrame and stall measurements in summary.json. Optical timing and publication can vary between boots, so differences between original and quiet runs cannot all be charged to the output calls.","",
        "The original log-on traces and the input-symbol hashes are under reference/. The complete Stage 1 kit carries the original source, raw optical evidence, images, libraries, route, build proofs and both manifests. The new library switch, the byte-identical flag-off object proof, both rebuilt timing binaries with symbols, and reproduction commands are included here."])
    (out/"report.md").write_text("\n".join(rows)+"\n",encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("kit","work","stage1","out"):p.add_argument("--"+n,type=Path,required=True)
    collect(p.parse_args())
