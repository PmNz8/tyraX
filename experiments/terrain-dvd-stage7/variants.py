"""Apply only the independently selected overlays."""
from compose7 import edit


def variant(d, group):
    if group.endswith("X"):
        group=group[:-1]
        edit(d,"qdvd_stats.hpp",("  if(pacedSpeed==77)return circuit(pose,frame,height);","""  if(pacedSpeed==78){
    // Identical pose generator. Return after 120, then after 960 fields.
    unsigned t=frame<360?0:frame<480?120:frame<720?0:frame<1680?300:
               frame<1860?600:frame<2040?660+frame-1860:0;
    return circuit(pose,t,height);
  }
  if(pacedSpeed==77)return circuit(pose,frame,height);"""))
        if group=="B":return
    if "P" in group:
        from planning import apply
        apply(d)
        group=group.split("P")[0]
        if not group:return
    if group in ("R1","R2","R12"):
        return
    if group in ("R123","R13","R123L"):
        from prewarm import prepare
        prepare(d)
        return
    raise ValueError(group)
