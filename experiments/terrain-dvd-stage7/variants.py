"""Apply only the independently selected overlays."""
from compose7 import edit


def variant(d, group):
    if "P" in group:
        from planning import apply
        apply(d)
        group=group.split("P")[0]
        if not group:return
    if group in ("R1","R2","R12"):
        return
    if group in ("R123","R13"):
        from prewarm import prepare
        prepare(d)
        return
    raise ValueError(group)
