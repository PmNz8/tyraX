"""Apply only the independently selected overlays."""
from compose7 import edit


def variant(d, group):
    if group in ("R1","R2","R12"):
        return
    if group in ("R123","R13"):
        from prewarm import prepare
        prepare(d)
        return
    raise ValueError(group)
