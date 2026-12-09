"""R3 uses public prebake and the regular BBox key before recording starts."""
from compose7 import HERE, edit


def prepare(d):
    body=(HERE/"prewarm.inc").read_text()
    (d/"prewarm.inc").write_text(body,newline="\n")
    edit(d,"overlay.py",
         ('    main.write_text(code, newline="\\n")', '''    code=inject(code, "  traceUpdate.finish();", """  if(measuring && infoBag)
    s6::warm(stapip.core,infoBag.get(),cameraPosition,cameraLookAt,frame);
  traceUpdate.finish();""")
    main.write_text(code, newline="\\n")'''),
         ('#include "arena.inc"', '#include "arena.inc"\\n#include "prewarm.inc"'))
    edit(d,"timeline.hpp",("extern U rangeLow,rangeHigh;", """extern U rangeLow,rangeHigh;
void warm(Tyra::StaPipCore&,Tyra::StaPipInfoBag*,const Tyra::Vec4&,const Tyra::Vec4&,U);"""))
