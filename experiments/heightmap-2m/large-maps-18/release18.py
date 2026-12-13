"""Canonical arms. Retain the C17c ELF for every historical control route."""
from paths18 import *
import build18,build17,campaign18
from campaign18 import BASELINES,WITNESS,MINIMAL
WORLD='draft6'
ART='atlas10'
MODE='19'
KNOBS='STONE=3456 LEAF=5616 TREE=21 MID=13 HIGH=7 UNDER=15 EDGE_R=149 MED_R=450 HIGH_R=1020 FAR_R=3420 ALPHA=39 PEAK_R=4096 ORDER=2'.split()
TARGETS={v:k for k,v in {**MINIMAL,**BASELINES,**WITNESS}.items()}
TARGETS.update(woods18='light17',control18='light17',loop18='light17',loopC='light17',bandsOn='light17',bandsOff='light17')
OPTIONS={'loop18':['LONGFORM=1'],'loopC':['LONGFORM=1'],'bandsOn':['RANGES=2'],'bandsOff':['RANGES=1']}
def legacy(a):
    assert a in BASELINES
    source=PARENT/'final/builds'/a
    out=WORK/'builds'/a
    for name in ('H6.elf','build.json','map.json'):write(out/name,(source/name).read_bytes())
    assert sha(out/'H6.elf')==doc(out/'build.json')['elf']
    build17.build16.baseline.base.lab.keep(a)
    print('Retained',a,sha(out/'H6.elf'),flush=True)

def prepare(arm):
    if arm in BASELINES:return legacy(arm)
    if arm=='disc':
        target=WORK/'candidate.iso'
        if not target.is_file():build18.master('play18','candidate')
        m=doc(target.with_suffix('.json'))
        assert m['sha256']==sha(target)
        assert m['files']['TYRAX.ELF']['sha256']==doc(RESULTS/'play18/build.json')['elf']
        print('DVD',entry(target),flush=True)
        return
    if arm=='plan':
        campaign18.registry()
        return
    parent=TARGETS[arm]
    control=arm in ('control18','loopC')
    mode='0' if control else MODE
    options=([] if control else KNOBS)+OPTIONS.get(arm,[])
    out=WORK/'builds'/arm
    if not (out/'build.json').is_file():
        build18.build(arm,parent,mode,WORLD,ART,*options)
    b=doc(out/'build.json')
    assert b['parent18']==parent and b['baseline18']==PIN
    assert b['elf']==sha(out/'H6.elf') and b['settings18']['MODE']==int(mode)
    for arg in options:
        k,v=arg.split('=')
        assert b['settings18'][k]==int(v)
    src=WORK/'build'/arm/'src'
    for k,v in b['source'].items():
        assert sha(src/k)==v,k
        if (HERE/k).is_file() and k.endswith(('.inc','.hpp')):assert sha(HERE/k)==v,k
    if not control:
        assert b['world18']==WORLD and b['atlas18']==ART
        assert b['pages18']==doc(DATA/WORLD/'author18.json')['outputs']['pages64.bin']
        assert b['peaks18']==entry(DATA/ART/'peaks.bin')
    build17.build16.baseline.base.lab.keep(arm)

if __name__=='__main__':
    build17.metadata()
    for arm in sys.argv[1:] or ['plan','play18','disc',*BASELINES,*[a for a in TARGETS if a!='play18']]:prepare(arm)
