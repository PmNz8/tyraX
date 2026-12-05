"""Derive a diagnostic-only overlay without altering the measured or playable source."""
import argparse
from pathlib import Path
import shutil


def insert(file, a, b):
    s=file.read_text(encoding="utf-8")
    if s.count(a)!=1: raise ValueError(f"{file}: expected one anchor {a}")
    file.write_text(s.replace(a,b),encoding="utf-8",newline="\n")


def make(src,out):
    shutil.copytree(src,out)
    shutil.copyfile(Path(__file__).with_name("qvisual.hpp"),out/"qvisual.hpp")
    overlay=out/"overlay.py"
    anchor="        path = outSource / unit"
    insert(overlay,anchor,'''        if unit.endswith("terrain_game.cpp"):
            source=inject(source,'#include "qdvd_stats.hpp"','#include "qdvd_stats.hpp"\\n#include "qvisual.hpp"')
            up="    cameraUp = Vec4(0.0F, 1.0F, 0.0F);"
            source=inject(source,up,up+"\\n    qvisual::pose(cameraPosition,cameraLookAt);")
            anchor="      qdvd_game::finish("
            source=inject(source,anchor,"      qvisual::capture(engine);\\n"+anchor)
'''+anchor)
    header=out/"qcut.hpp"
    anchor="  uint32_t revision() const"
    insert(header,anchor,"  Change diagnosticSplit(uint32_t n) const { return change(Kind::Split,n,1); }\n"+anchor)
    runtime=out/"qdvd_runtime.hpp"
    insert(runtime,'#include "qdvd_store.hpp"','#include "qdvd_store.hpp"\n#include "qvisual.hpp"')
    if "const auto& change=previousChange;" in runtime.read_text():
        insert(runtime,"const auto& change=previousChange;","auto change=previousChange;")
    anchor="  if (pressure) --pressure;"
    insert(runtime,anchor,"  if (terrain_stage2::measuring) change=qvisual::fixed(store.cut);\n"+anchor)
    anchor="  store.cut.draw(view,[&](Word id){"
    insert(runtime,anchor,'''  qvisual::observe(store.cut,epoch);
  if (qvisual::mode) view.planeMask=0;
'''+anchor)
    anchor="    const auto& n=store.nodes[id];"
    insert(runtime,anchor,anchor+"\n    qvisual::mark(id,n.records);")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();make(a.source,a.out)
