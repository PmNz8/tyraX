"""Pin every measured build separately and replay the recorded toolchain in a new directory."""
from lab11 import *
from anchors11 import anchors
import restore10 as oldbuild
from restore10 import digest,version,zipfile
from build10 import OLD
MEDIA=Path(os.environ['H9_MEDIA'])
oldbuild.R=R;oldbuild.D=D;oldbuild.W=W;oldbuild.MEDIA=MEDIA
def payload(rec):
    base=(OLD/'media/base.f32').read_bytes()
    assert len(base)==66564 and digest(base)=='a8ddff322b2bdc91a3b8dc9af7d2e8adfd6e25092b4388c36fda26975c220855'
    scene=(MEDIA/'scene.bin').read_bytes() if rec['render'] else b''
    if scene:assert digest(scene)==rec['scene']==load(R/'pin.json')['scene']
    extra=anchors(MEDIA,rec['objects']>16)if scene and rec.get('entry')else b''
    if 'anchors'in rec:assert digest(extra)==rec['anchors']
    result=base+bytes(60)+scene+extra
    assert digest(result)==rec['input']
    return result
oldbuild.payload=payload
verify=oldbuild.verify
restore=oldbuild.restore
def record():
    index=load(T/'results/SOURCES.json')
    forms={};blobs={};runs={}
    for f in sorted((W/'builds').glob('*/build.json')):
        arm=f.parent.name;rec=load(f)
        if not (R/arm).exists():continue
        keep(arm)
        commit=rec['revision']
        if arm in CONTROLS:
            prev=index['builds'][CONTROLS[arm]]
            assert prev['elf']==rec['elf'] and sha(f)==prev['receipt']
            commit=prev['commit']
        assert sha(f.parent/'H6.elf')==rec['elf']
        payload(rec)
        vals=version(commit,tuple(sorted(rec['sourcePaths'].values())))
        for name,h in rec['source'].items():
            b=vals[rec['sourcePaths'][name]]
            if name=='config.hpp':b=rec['preamble'].encode()+b
            assert digest(b)==h,(arm,name,commit)
            if arm not in CONTROLS:assert sha(W/'build'/arm/'src'/name)==h
            blobs[h+'/'+name]=b
        forms[arm]=dict(commit=commit,headAtBuild=rec['revision'],receipt=sha(f),layout=sha(R/arm/'map.json'),
            source=rec['source'],elf=rec['elf'],logger=rec['logger'],validation=rec['validation'],
            input=rec['input'],scene=rec['scene'],anchors=rec.get('anchors'))
    with zipfile.ZipFile(R/'source.zip','w')as z:
        for k,b in sorted(blobs.items()):z.writestr(zipfile.ZipInfo(k),b,compress_type=zipfile.ZIP_DEFLATED)
    discs={'stage10':load(T/'results/play/disc.json'),'play':load(Path(os.environ['H11_DISC']).with_suffix('.json'))}
    assert discs['play']['files']['TYRAX.ELF']['sha256']==forms['play']['elf']
    assert discs['play']['files']['PAGES.BIN']['sha256']==discs['stage10']['files']['PAGES.BIN']['sha256']==load(R/'pin.json')['pages']
    save(R/'play/disc.json',discs['play'])
    for p in sorted(R.glob('*/*/run.json')):
        key=p.parent.relative_to(R);arm=key.parts[0];info=load(p)
        assert info['elf']==forms[arm]['elf'],key
        disc=next(k for k,v in discs.items() if v['sha256']==info['disc'])
        if info['config']=='disc':assert not info['hostfs'] and info['elf']==discs[disc]['files']['TYRAX.ELF']['sha256']
        runs[key.as_posix()]=dict(disc=disc,elf=info['elf'],config=info['config'],receipt=sha(p),
            raw={f.name:sha(f)for f in sorted(p.parent.iterdir())if f.is_file()and f.name!='run.json'})
    save(R/'SOURCES.json',dict(archive=sha(R/'source.zip'),builds=forms,discs=discs,runs=runs,
                   stage10Handoff=PIN,stage10Runtime=SOURCE,stage10Larger=LARGE))
def rebuilt(path):
    out={}
    for arm,b in verify()['builds'].items():
        rec=load(path/arm/'rebuilt.json')
        assert rec['elf']==b['elf']==sha(path/arm/'H6.elf')
        out[arm]=rec
    save(R/'rebuilds.json',out)
    print(len(out),'exact ELF rebuilds')
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='record':record()
    idx=verify('--analysis'in sys.argv)
    if mode=='rebuilt':rebuilt(Path(sys.argv[2]))
    elif mode not in ('verify','record'):
        names=idx['builds'] if mode=='all' else mode.split(',')
        for k in names:
            dest=Path(sys.argv[2]).resolve()/k
            restore(k,dest,idx)
            shutil.copyfile(R/k/'map.json',dest/'map.json')
