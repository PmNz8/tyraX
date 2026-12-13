"""Verify the two post-selection image probes independently of the DVD."""
from paths18 import *
import facade18,footview18
REFERENCE=HERE/'results/extras18.json'

def verify(init=False):
    measured={}
    for arm,script in [('facade18',facade18),('footview',footview18)]:
        check=script.compare_units()
        p=WORK/'build'/arm
        b=doc(WORK/'builds'/arm/'build.json')
        units={name:sha(p/'src'/name)for name in b['source']}
        assert b['source']==units and units['game.cpp']==sha(p/'src/h5.cpp')
        assert b['input']==sha(p/'input.bin')==sha(p/'src/ee/replay.bin')
        assert b['material17']==sha(p/'material.bin')
        assert b['library18']==entry(p/'library.bin') and b['peaks18']==entry(p/'peaks.bin')
        program=entry(WORK/'builds'/arm/'H6.elf')
        assert check['probe']==program['sha256']==b['elf']
        measured[arm]=dict(elf=program,count=len(units),source=signature(units),
                           observer=entry(Path(script.__file__)),comparison=check)
    save(RESULTS/'extras18.json',measured)
    if init:
        if REFERENCE.exists():raise FileExistsError(REFERENCE)
        save(REFERENCE,measured)
    assert measured==doc(REFERENCE),measured
    print('Additional image observers verified',sha(REFERENCE),flush=True)

if __name__=='__main__':verify(sys.argv[1:]==['--init'])
