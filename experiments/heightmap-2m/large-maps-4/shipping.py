"""Allow-listed delivery with virtual kit files from the exact referenced engine revision."""
from pathlib import Path
import json,sys,hashlib,subprocess,zipfile,gzip,os
D=Path(__file__).resolve().parent
P=D.parent;B=P/'large-maps-3';R=P.parents[1]
sys.path.insert(0,str(B))
import delivery as prior
from handoff import info,sha,asjson,read
BASE=read(D/'plan.json')['base']
def git(*args):return subprocess.check_output(['git',*args],cwd=D).decode().strip()
def dependencies():
    yield from prior.dependencies()
    for f in B.iterdir():
        if f.suffix in ('.py','.cpp','.hpp') or f.name in ('protocol.json','MODEL.md','README.md','RAPORT_PL.md','RESUME.md'):
            yield f
    for name in ['metrics.json.gz','EVENTS.md','WORK.md','TIMING.md','MOTION.md']:
        yield B/'results'/name
    for p in (B/'results/raw').glob('*.json.gz'):
        if p.name.startswith(('B1-','F1-','B21-turn-disc-r4096-w32768.json','F20-arc-disc-r4096-w32768-delay.',
                             'F21-edge-disc-r4096-w32768-cap3000.')):yield p
def kit():
    prefix='large-maps-4/kit/'
    if (D/'kit').is_dir():
        for f in sorted((D/'kit').rglob('*')):
            if f.is_file():yield f.relative_to(P).as_posix(),f.read_bytes()
        return
    root=R/'vendor/tyra/engine/inc'
    for f in sorted(root.rglob('*')):
        if f.is_file():yield prefix+'inc/'+f.relative_to(root).as_posix(),f.read_bytes()
    for source,name in [(R/'vendor/tyra/LICENSE','LICENSE-tyra'),(R/'LICENSE','LICENSE'),(R/'LICENSE-EXCEPTION.md','LICENSE-EXCEPTION.md')]:
        yield prefix+name,source.read_bytes()
    with zipfile.ZipFile(P/'stage4/results/game.zip') as z:
        blob=z.read('stage4/links_bounds/build/libtyra.a')
    assert sha(blob)==read(D/'ee/build.json')['library']
    yield prefix+'libtyra.a',blob
def members():
    for f in sorted(dependencies()):yield f.relative_to(P).as_posix(),f.read_bytes()
    for f in sorted(D.rglob('*')):
        if not f.is_file() or f.name=='MANIFEST.json' or 'kit' in f.relative_to(D).parts:continue
        rel=f.relative_to(D)
        if '__pycache__' in rel.parts:continue
        assert f.suffix in '.md .json .gz .mp4 .png .py .txt .ini .hpp .cpp .elf .bin .done .npz'.split(),rel
        yield f.relative_to(P).as_posix(),f.read_bytes()
    yield from kit()
def manifest():
    previous=read(B/'MANIFEST.json');data={k:previous[k]for k in ('release','masterAsset','tag','omitted')}
    data.update(base=BASE,stage2=read(B/'protocol.json')['base'],pr=12,branch='codex/h2-large-maps-ground-ee',
        reference='https://github.com/PmNz8/tyraX/pull/11',renderer='c832580a9f3cfa66977aa6e0c0528c6d1ce505aa',
        sourceKit='Archive-only extraction from vendor/tyra/engine/inc and stage4/results/game.zip at the frozen base',
        baseZip=dict(file='TyraX_H2_duze_mapy_etap3.zip',bytes=44417677,sha256='72d3bf2a0a35d9d0c6b9b4b2099ed073e7f52c375b8958263bb34fe82cb9aba8'),
        versions=read(D/'results/host.json.gz')['versions'],runtimeKey=read(D/'results/metrics.json.gz')['key'],files={})
    for name,blob in members():
        assert name not in data['files'] and len(blob)<20000000,name
        record=info(blob)
        if name in previous['files']:assert previous['files'][name]==record,name
        data['files'][name]=record
    (D/'MANIFEST.json').write_bytes(asjson(data))
    print(len(data['files']),'members')
def verify():
    receipt=read(D/'MANIFEST.json')
    assert receipt['base']==BASE
    extra=dict(kit())
    for name,rec in receipt['files'].items():assert info(extra[name] if name in extra else (P/name).read_bytes())==rec,name
    assert set(extra)=={s for s in receipt['files'] if s.startswith('large-maps-4/kit/')}
    assert read(D/'ee/build.json')['elf']==read(D/'results/ee/run.json')['elf']==sha((D/'ee/H4.elf').read_bytes())
    assert read(D/'ee/replay.json.gz')['sha256']==sha((D/'ee/replay.bin').read_bytes())
    if (P/'PACKAGE.json').is_file():
        pack=read(P/'PACKAGE.json');assert pack['base']==BASE and pack['manifest']==info((D/'MANIFEST.json').read_bytes())
        print('Commit',pack['commit'])
    print('Verified',len(receipt['files']),'files')
    return receipt
def pack(filename):
    data=verify();rev=git('rev-parse','HEAD');tracked=git('ls-files','--','.')
    assert not git('status','--porcelain','--','.')
    assert not git('diff','--name-only',BASE,'--','../large-maps-1','../large-maps-2','../large-maps-3','../stage4','../inputs','../../../vendor/tyra')
    local={p.split('/',1)[1] for p in data['files'] if p.startswith('large-maps-4/') and not p.startswith('large-maps-4/kit/')}
    assert set(tracked.splitlines())==local|{'MANIFEST.json'},set(tracked.splitlines())^local
    url='https://github.com/PmNz8/tyraX/tree/'+rev+'/experiments/heightmap-2m/large-maps-4'
    doc=(D/'MANIFEST.json').read_bytes()
    receipt=asjson(dict(commit=rev,source=url,pr='https://github.com/PmNz8/tyraX/pull/12',base=BASE,
        entry='large-maps-4/RAPORT_PL.md',instructions='large-maps-4/RESUME.md',manifest=info(doc)))
    with zipfile.ZipFile(filename,'x',compression=zipfile.ZIP_DEFLATED) as z:
        def add(name,blob):
            f=zipfile.ZipInfo(name,(2026,12,9,0,0,0));f.compress_type=zipfile.ZIP_DEFLATED;z.writestr(f,blob)
        add('PACKAGE.json',receipt);add('large-maps-4/MANIFEST.json',doc)
        for name,blob in members():add(name,blob)
    with zipfile.ZipFile(filename) as z:
        assert not z.testzip() and len(z.namelist())==len(data['files'])+2
        assert z.read('PACKAGE.json')==receipt and z.read('large-maps-4/MANIFEST.json')==doc
        for name,rec in data['files'].items():assert info(z.read(name))==rec,name
    item=info(filename.read_bytes())
    filename.with_suffix('.zip.sha256').write_bytes((item['sha256']+'  '+filename.name+'\n').encode())
    print(rev,item)
if __name__=='__main__':
    if sys.argv[1]=='manifest':manifest()
    elif sys.argv[1]=='verify':verify()
    elif sys.argv[1]=='pack':pack(Path(sys.argv[2]))
    else:raise SystemExit('manifest | verify | pack output.zip')
