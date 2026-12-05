"""Instrument the final game fixture for a post-loop GS readback on a fixed camera."""
from pathlib import Path
import argparse
import shutil
def main(a):
    shutil.copytree(a.overlay,a.out)
    old=a.stage1/"visual/qvisual.hpp"
    shutil.copyfile(old,a.out/"qvisual.hpp")
    r=a.out/"qdvd_runtime.hpp"
    code=r.read_text()
    before="  store.cut.draw(view,[&](Word id){"
    draw="current.records+=p.records;"
    assert code.count(before)==1 and code.count(draw)==1
    code=code.replace(before,"  qvisual::observe(store.cut,epoch);\n"+before)
    code=code.replace(draw,"qvisual::mark(id,p.records); "+draw)
    r.write_text('#include "qvisual.hpp"\n'+code,encoding="utf-8",newline="\n")
    p=a.out/"overlay.py";s=p.read_text()
    # Wrap the normal code generator; the runtime owns the real fixed cut and cull mode.
    s+='''
_base_overlay = overlay
def overlay(project, outSource):
    _base_overlay(project, outSource)
    p=outSource/"src/terrain_game.cpp"
    s=p.read_text(encoding="utf-8")
    up="    cameraUp = Vec4(0.0F, 1.0F, 0.0F);"
    done="      qdvd_game::finish("
    for anchor in (up,done):
        if s.count(anchor)!=1: raise ValueError(anchor)
    s='#include "qvisual.hpp"\\n'+s.replace(up,up+"\\n    qvisual::pose(cameraPosition,cameraLookAt);")
    s=s.replace(done,"      qvisual::frame=frame; qvisual::records=qdvd_game::current.records; qvisual::capture(engine);\\n"+done)
    p.write_text(s,encoding="utf-8",newline="\\n")
'''
    p.write_text(s,encoding="utf-8",newline="\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("overlay","out","stage1"):p.add_argument("--"+n,type=Path,required=True)
    main(p.parse_args())

