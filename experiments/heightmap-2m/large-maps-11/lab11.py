"""Use the stage 10 serial launcher with an independent destination and pinned optical input."""
from pathlib import Path
import sys,os
D=Path(__file__).resolve().parent
T=D.parent/'large-maps-10'
sys.path.insert(0,str(T))
os.environ.setdefault('H9_RESULTS',str(D/'results'))
import lab10 as prev
from lab10 import *
D=T.parent/'large-maps-11'
SOURCE='ad168e7e853577fcb06d72798cfe10e9119953af'
PIN='072a70b435a74080ac5d60215a78918541ab5d25'
LARGE='a06908925b34d11086a4c841a0cbdb8c9cff46d9'
CONTROLS={'base':'live','original':'play','before':'proof','bare':'terrain','more':'fulllive','oldmore':'heavy1'}
# The retained terrain cache is compiled out in both controls and probes.
# Use its spare word for the entry state without growing long-route records.
prev.FIELDS=prev.FIELDS.replace('retained','screen')
def config(label,check=False):
    head,policy,chase,parts,*photo=label.split('_')
    tag=head.split('-')[0]
    tests={'relocate':(21,620,180),'pad':(22,820,180),'hover':(23,320,0)}
    if tag not in tests:return prev.config(label,check)
    route,n,prep=tests[tag]
    return ' '.join(map(str,[route,7168,1,n,prep,23 if check else 0,chase,parts,policy,photo[0]if photo else 0]))
old.cfg=config
def pin():
    import zipfile
    import protocol10
    hashes=load(T/'results/pin.json')
    hashes['review']='9c37cc37733c5f1d388ce3c0964d17c1e0abd0fde437fa2a65f7c8e506a20172'
    hashes['disc']=load(T/'results/play/disc.json')['sha256']
    assert sha(old.MEDIA)==hashes['disc']
    assert load(old.MEDIA.with_suffix('.json'))==load(T/'results/play/disc.json')
    kit=Path(os.environ['H2ROOT'])/'TyraX_H2_duze_mapy_etap10_ANALIZA.zip'
    assert sha(kit)==hashes['review']
    with zipfile.ZipFile(kit) as z:
        assert json.loads(z.read('PACKAGE.json'))['checkout']==PIN
    save(R/'pin.json',hashes)
    protocol10.verify()
    index=load(T/'results/SOURCES.json')
    for arm,name in CONTROLS.items():
        table=index['builds'][name]
        assert table['commit']==(LARGE if name in ('fulllive','heavy1') else SOURCE)
        src=Path(os.environ['H2ROOT'])/'LargeMap-10/builds'/name
        dst=W/'builds'/arm;dst.mkdir(exist_ok=True,parents=True)
        for file,key in [('H6.elf','elf'),('build.json','receipt'),('map.json','layout')]:
            assert sha(src/file)==table[key],(arm,key)
            if (dst/file).exists():assert sha(dst/file)==table[key],(arm,file)
            else:shutil.copyfile(src/file,dst/file)
        keep(arm)
    print('Stage 10 release, optical pages and controls match',flush=True)
def keep(arm):
    dst=R/arm;dst.mkdir(exist_ok=True,parents=True)
    for name in ('build.json','map.json'):
        src=W/'builds'/arm/name
        if (dst/name).exists():assert sha(dst/name)==sha(src)
        else:shutil.copyfile(src,dst/name)
def jobs(words):
    for word in words:
        if word=='pin':pin();continue
        arm,*labels=word.split(':')
        assert labels
        keep(arm)
        print(arm,labels,flush=True)
        series(arm,labels)
if __name__=='__main__':jobs(sys.argv[1:])
