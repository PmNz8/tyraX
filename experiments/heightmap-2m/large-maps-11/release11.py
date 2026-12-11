"""Assemble the private review archive and verify every file against the original."""
from restore11 import *
from release9 import write,check
from anchors11 import heights
ROOT=Path(os.environ.get('H2ROOT',W.parent)).resolve()
STEM='TyraX_H2_duze_mapy_etap11'
def kit():
    p=ROOT/'TyraX_H2_duze_mapy_etap10_ANALIZA.zip'
    assert sha(p)==load(R/'pin.json')['review']
    with zipfile.ZipFile(p)as z:
        for name in z.namelist():
            if name in ['LICENSE','LICENSE-EXCEPTION.md']or name.startswith('host/')or (
                name.startswith('large-maps-') and not name.startswith('large-maps-10/')):
                yield name,z.read(name)
            if name.startswith('large-maps-10/'):
                rel=name.split('/',1)[1]
                if (('/' not in rel and rel.endswith(('.py','.hpp','.cpp','.md'))) or rel.startswith('docs/img/')
                    or rel in ('results/pin.json','results/sites.json','results/SOURCES.json','results/play/disc.json',
                               'results/live/speed40-1_10_1_3/run.json')):
                    assert (T/rel).read_bytes()==z.read(name)
                    yield name,z.read(name)
def include(rel):
    if rel.startswith(('.git','__pycache__','results/quality/','results/denials/','results/footprints/')):return False
    if rel.endswith(('.gs','.pyc','.elf','.iso','.bin','.mp4','H6.xyz.gz')):return False
    if not rel.endswith('H6.bin.gz'):return True
    _,arm,case,_=rel.split('/')
    tag=case.split('_')[0]
    if arm in ('play','original','bare','terrain','memory','big','oldmore'):return True
    if arm in ('base','live'):
        return tag in ('long20-1','long40-1','speed20-1','speed40-1','start-new','blind-new','relocate',
            'flight','pivot','diagonal','reserve','mix','pressure','fault','pad','hover') and len(case.split('_'))==4
    if arm in ('more','full'):return len(case.split('_'))==4
    if arm in ('proof','before','script','meter'):return tag in ('blind','start','start-new','blind-new','relocate','pad','hover')and len(case.split('_'))==4
    if arm.startswith('traced'):return tag.startswith('long40')
    return False
def package(path,preview=False):
    idx=verify()
    items=dict(kit())
    for name,h in load(N/'results/offline.json')['observer'].items():assert digest(items['host/'+name])==h
    for p in sorted(D.rglob('*')):
        if p.is_file():
            rel=p.relative_to(D).as_posix()
            if include(rel):items['large-maps-11/'+rel]=p
    items['media/scene.bin']=MEDIA/'scene.bin'
    for k in (170,250):
        items[f'media/anchor{k}.f32']=heights(MEDIA,k==250).tobytes()
        assert digest(items[f'media/anchor{k}.f32'])==load(R/('play'if k==170 else 'big')/'build.json')['anchors']
    items['builds/play/H6.elf']=W/'builds/play/H6.elf'
    items['builds/play/build.json']=R/'play/build.json'
    if not preview:
        for suffix in ['_RAPORT_PL.md','_instrukcja.md','_DVD.json','_DVD.iso.sha256']:
            items[STEM+suffix]=ROOT/(STEM+suffix)
        for rec in load(R/'gs.json')['captures'].values():
            for name,b in rec['frames'].items():
                f=ROOT/(STEM+'_GS')/name
                assert sha(f)==b['sha256']
                items[STEM+'_GS/'+name]=f
        items[STEM+'_GS/SHA256SUMS.txt']=ROOT/(STEM+'_GS')/'SHA256SUMS.txt'
    assert sha(items['builds/play/H6.elf'])==idx['builds']['play']['elf']
    write(path,items,dict(stage=11,reviewOnly=preview,release=idx['discs']['play'],
         checkout=subprocess.check_output(['git','rev-parse','HEAD'],cwd=D,text=True).strip(),
         external='H2 grid and page image, BIOS, emulator, EE SDK and runtime, Python packages, ffmpeg for new videos. Full raw timing series in draft 19.'))
if __name__=='__main__':
    if sys.argv[1]=='check':check(Path(sys.argv[2]))
    elif sys.argv[1]=='preview':package(Path(sys.argv[2]),True)
    elif sys.argv[1]=='analysis':package(ROOT/(STEM+'_ANALIZA.zip'))
    else:raise ValueError(sys.argv)
