"""Keep disassembly of the actual linked FINISH path from the measured executable."""
from lab12 import *
import re
def save_symbols():
    listing=WORK/"build/B/listing.txt";functions={
        "Tyra::RendererCoreSync::align3D()","Tyra::RendererCoreSync::waitAndClear()",
        "Tyra::RendererCoreSync::check()","Tyra::RendererCoreSync::clear()",
        "Tyra::RendererCoreSync::sendPath1Req()","Tyra::Path1::sendDrawFinishTag()"}
    blocks={};current=None
    with listing.open(encoding="utf-8",errors="replace") as stream:
        for s in stream:
            h=re.fullmatch(r"[0-9a-f]+ <(.+)>:\s*",s)
            if h:
                current=h[1] if h[1] in functions else None
                if current:blocks[current]=[]
            if current:blocks[current].append(s.rstrip())
    assert set(blocks)==functions
    rec=load(RESULTS/"B/build.json")
    save(RESULTS/"linked-fence.json",dict(elf=rec["elf"],library=rec["library"],headers=rec["headers"],
        listing=digest(listing),functions=blocks))
if __name__=="__main__":save_symbols()
