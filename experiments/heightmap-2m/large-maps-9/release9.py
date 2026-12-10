"""Package the local asset backup separately from the compact review archive."""
from restore9 import *
from pathlib import PurePosixPath
ROOT=Path(os.environ.get('H2ROOT',W.parent)).resolve()
STEM='TyraX_H2_duze_mapy_etap9'
def check(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist();assert len(names)==len(set(names))
        idx=json.loads(z.read('PACKAGE.json'))
        assert sorted(names)==sorted([*idx['files'],'PACKAGE.json'])
        for name,(n,h) in idx['files'].items():
            assert not PurePosixPath(name).is_absolute() and '..'not in PurePosixPath(name).parts
            b=z.read(name);assert n==len(b) and digest(b)==h,name
        print('Verified',path.name,len(names),path.stat().st_size,sha(path),flush=True)
def write(path,items,meta):
    path.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path,'x') as z:
        entries={}
        for name,src in sorted(items.items()):
            b=src if isinstance(src,bytes) else src.read_bytes()
            entries[name]=[len(b),digest(b)]
            z.writestr(zipfile.ZipInfo(name),b,compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('PACKAGE.json'),(json.dumps(dict(meta,files=entries),ensure_ascii=False,indent=2)+'\n').encode())
    check(path)
    path.with_name(path.name+'.sha256').write_text(sha(path)+'  '+path.name+'\n',newline='\n')
def sources():
    base=Path(os.environ['H2MODELS']).resolve()
    index=load(R/'assets.json');assets=[index['player'],index['decorTexture']]
    for obj in index['objects']:
        for group in obj['variants']:assets.extend([group['obj'],group['mtl']])
    items={}
    for x in assets:
        f=base/x['path'];assert sha(f)==x['sha256']
        items['models/'+x['path']]=f
    assert len(items)==22
    items['media/scene.bin']=MEDIA/'scene.bin';assert sha(items['media/scene.bin'])==index['binary']['sha256']
    items['media/assets.json']=R/'assets.json'
    for k,b in load(R/'SOURCES.json')['builds'].items():
        elf=W/'builds'/k/'H6.elf';assert sha(elf)==b['elf']
        items['builds/'+k+'/H6.elf']=elf
        items['builds/'+k+'/build.json']=R/k/'build.json'
    write(ROOT/(STEM+'_ZASOBY.zip'),items,dict(selectedInputs=len(assets),referenceOnly=index['comparison']['path'],
         release=load(R/'play/disc.json'),scope='Local selected model sources and measured executables, excluding the map, SDK, BIOS and comparison model.'))
def kit():
    p=ROOT/'TyraX_H2_duze_mapy_etap8_ANALIZA.zip'
    assert sha(p)=='493ef9b9ec5d1570123dba455e456e3656b7eb7c449f4edb8678f11ae2fc71d1'
    with zipfile.ZipFile(p)as z:
        for name in z.namelist():
            q=PurePosixPath(name)
            if name in ['LICENSE','LICENSE-EXCEPTION.md'] or (name.startswith('large-maps-') and
                (len(q.parts)==2 and q.suffix in ('.py','.cpp','.hpp','.ini','.json','.h','.c','.md') or
                 name.startswith(('large-maps-1/data/','large-maps-4/kit/','large-maps-6/kit/')) or
                 name.endswith(('/ee/build.json','/media/base.f32','/results/SOURCES.json')))):
                yield name,z.read(name)
def analysis(path):
    idx=verify();items=dict(kit())
    for name,h in load(R/'offline.json')['observer'].items():
        file=Path(os.environ['H2HOST'])/name
        assert sha(file)==h
        items['host/'+name]=file
    for p in sorted(D.rglob('*')):
        if not p.is_file():continue
        rel=p.relative_to(D).as_posix()
        if rel.startswith(('.git','__pycache__'))or p.suffix in ('.pyc','.elf','.gs','.bin','.mp4'):continue
        if rel.startswith(('results/quality/','results/paths/','results/denials/'))or rel.endswith('H6.xyz.gz'):continue
        if rel.endswith('H6.bin.gz')and not (rel.startswith(('results/pin/','results/play/','results/terrain/','results/memory/'))or
            (rel.startswith('results/live/')and rel.split('/')[2] in [
            'flight_2_0_0','pivot_2_0_0','mix_2_1_3','mix_0_1_3','pivot_0_1_3','pivot_2_1_3',
            'speed20-1_2_1_3','speed40-1_2_1_3','speed40_2_1_0','speed40_2_1_1','speed40_2_1_2',
            'long40-1_2_1_3','long20-1_2_1_3','pressure_2_1_3','fault_2_1_3','blind_2_1_3'])):continue
        items['large-maps-9/'+rel]=p
    for p in (ROOT/(STEM+'_GS')).glob('*.png'):items[STEM+'_GS/'+p.name]=p
    for suffix in ['_RAPORT_PL.md','_instrukcja.md','_DVD.json','_DVD.iso.sha256','_ZASOBY.zip.sha256']:
        items[STEM+suffix]=ROOT/(STEM+suffix)
    items['media/scene.bin']=MEDIA/'scene.bin';items['builds/play/H6.elf']=W/'builds/play/H6.elf'
    items['builds/play/build.json']=R/'play/build.json'
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=D,text=True).strip()
    write(path,items,dict(head=head,source=idx['builds']['play']['commit'],draft='https://github.com/PmNz8/tyraX/pull/17',
        scope='Local review with runtime payload, playable ELF and selected raw logs. External map, original model sources, PS2DEV, emulator, BIOS, recordings and omitted raw logs are described in RESUME.md.'))
if __name__=='__main__':
    if sys.argv[1]=='sources':sources()
    elif sys.argv[1]=='check':check(Path(sys.argv[2]))
    else:analysis(Path(sys.argv[2]))
