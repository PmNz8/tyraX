"""Verify the frozen-pose observer programs separately from the release ELF set."""
from paths18 import *
REFERENCE=HERE/'results/observers18.json'
def verify(init=False):
    measured={}
    for arm,report in [('still18','freeze18'),('focus18','focus18')]:
        p=WORK/'build'/arm
        b=doc(WORK/'builds'/arm/'build.json')
        units={name:sha(p/'src'/name)for name in b['source']}
        assert b['source']==units and units['game.cpp']==sha(p/'src/h5.cpp')
        assert b['input']==sha(p/'input.bin')==sha(p/'src/ee/replay.bin')
        assert b['material17']==sha(p/'material.bin')
        assert b['library18']==entry(p/'library.bin') and b['peaks18']==entry(p/'peaks.bin')
        program=entry(WORK/'builds'/arm/'H6.elf')
        assert program['sha256']==b['elf']
        measured[arm]=dict(elf=program,units=len(units),source=signature(units),
            settings=entry(RESULTS/report/'registry.json'))
    measured['habitat']={k:entry(RESULTS/'habitat18'/k)for k in ('census.json','lookups.json')}
    save(RESULTS/'observers18.json',measured)
    if init:
        if REFERENCE.exists():raise FileExistsError(REFERENCE)
        save(REFERENCE,measured)
    assert measured==doc(REFERENCE),measured
    print('Observers and census verified',sha(REFERENCE),flush=True)
if __name__=='__main__':verify(sys.argv[1:]==['--init'])
