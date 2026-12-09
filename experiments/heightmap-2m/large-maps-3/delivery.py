"""Assemble the PC study by allow-list. Verification only needs the standard library."""
from pathlib import Path
import json,sys,hashlib,subprocess,zipfile,gzip
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
B=PARENT/'large-maps-2'
sys.path.insert(0,str(B))
from handoff import sha,info,asjson,read,dependencies as first
BASE=read(HERE/'protocol.json')['base']
def git(*args):return subprocess.check_output(['git',*args],cwd=HERE).decode().strip()
def dependencies():
    yield from first()
    for f in B.iterdir():
        if f.suffix in ('.py','.cpp','.hpp') or f.name in ('study.json','COST.md','MODEL.md','README.md','RESUME.md','RAPORT_PL.md'):
            yield f
    yield from (B/'results/cameras').glob('*.json.gz')
    yield B/'results/proof.json.gz'
    yield B/'results/grazing.json'
    suffix='-disc-r4096-w32768-t7168-b4499327'
    main=suffix+'-full-u192-m16-q972-d3-group-yaw'
    for k in ('turn-view'+suffix,'jitter-axis'+suffix,'ridge-hull'+main,'turn-belt'+main,
              'turn-belt'+main.replace('-full','-sparse'),'pressure-belt'+main+'-track'):
        yield B/'results/raw'/(k+'.json.gz')
    for rt in read(HERE/'protocol.json')['suite']:yield B/'results/dense'/(rt+'-belt'+main+'.json.gz')
def manifest():
    previous=read(B/'MANIFEST.json')
    data={k:previous[k]for k in ('release','masterAsset','tag','omitted')}
    data.update(base=BASE,branch='codex/h2-large-maps-cadence',stage2='https://github.com/PmNz8/tyraX/pull/10',
        recovery='See RESUME.md for the original master and encoder commands.',
        previousZip=dict(filename='TyraX_H2_duze_mapy_etap2.zip',bytes=38781368,
            sha256='5b3005fd8345f1af28c8ac431df0453e6eaa95a1427a45daaa7b7c3f63b4b770'),
        versions=read(HERE/'results/assurance.json.gz')['versions'],runtimeKey=read(HERE/'results/metrics.json.gz')['code'],files={})
    sources=[p for p in HERE.iterdir() if p.suffix in ('.md','.py','.cpp','.hpp','.json') and p.name!='MANIFEST.json']
    results=[p for p in (HERE/'results').rglob('*') if p.is_file() and p.suffix in ('.json','.gz','.png','.md','.mp4')]
    for p in sorted([*dependencies(),*sources,*results]):
        name=p.relative_to(PARENT).as_posix()
        assert name not in data['files'] and p.stat().st_size<35_000_000,name
        data['files'][name]=info(p.read_bytes())
        if not name.startswith('large-maps-3/') and name in previous['files']:
            assert data['files'][name]==previous['files'][name],name
    data['sourceHash']=sha(asjson({k:v for k,v in data['files'].items() if k.endswith(('.py','.cpp','.hpp','.json')) and '/results/' not in k}))
    (HERE/'MANIFEST.json').write_bytes(asjson(data))
    print(len(data['files']),'files, source',data['sourceHash'])
def verify():
    m=read(HERE/'MANIFEST.json')
    for f,expected in m['files'].items():assert info((PARENT/f).read_bytes())==expected,f
    assert sha(asjson({k:v for k,v in m['files'].items() if k.endswith(('.py','.cpp','.hpp','.json')) and '/results/' not in k}))==m['sourceHash']
    if (PARENT/'PACKAGE.json').exists():
        receipt=read(PARENT/'PACKAGE.json')
        assert receipt['manifest']==info((HERE/'MANIFEST.json').read_bytes()) and receipt['base']==BASE
        print('Package commit',receipt['commit'])
    print('Verified',len(m['files']),'members, base',m['base'])
    return m
def pack(zipname):
    m=verify()
    paths=('.', '../large-maps-1','../large-maps-2','../inputs')
    assert not git('status','--porcelain','--',*paths)
    assert not git('diff','--name-only',BASE,'--',*paths[1:])
    rev=git('rev-parse','HEAD');prefix='experiments/heightmap-2m/'
    members=sorted([*m['files'],'large-maps-3/MANIFEST.json'])
    tracked=set(git('ls-files','--full-name','--',*paths).splitlines())
    assert all(prefix+f in tracked for f in members)
    assert not [f for f in tracked if f.startswith(prefix+'large-maps-3/') and f[len(prefix):] not in members]
    source='https://github.com/PmNz8/tyraX/tree/'+rev+'/'+prefix+'large-maps-3'
    package=asjson(dict(commit=rev,source=source,base=BASE,entry='large-maps-3/RAPORT_PL.md',
               instructions='large-maps-3/RESUME.md',manifest=info((HERE/'MANIFEST.json').read_bytes())))
    with zipfile.ZipFile(zipname,'x') as out:
        for f in [*members,'PACKAGE.json']:
            z=zipfile.ZipInfo(f,(2026,12,9,0,0,0));z.compress_type=zipfile.ZIP_DEFLATED
            out.writestr(z,package if f=='PACKAGE.json' else (PARENT/f).read_bytes())
    with zipfile.ZipFile(zipname) as z:
        assert not z.testzip() and sorted(z.namelist())==sorted([*members,'PACKAGE.json'])
        for f,record in m['files'].items():assert info(z.read(f))==record,f
        assert info(z.read('large-maps-3/MANIFEST.json'))==json.loads(package)['manifest']
    data=info(zipname.read_bytes())
    zipname.with_suffix('.zip.sha256').write_bytes((data['sha256']+'  '+zipname.name+'\n').encode())
    print(rev,data)
if __name__=='__main__':
    if sys.argv[1]=='manifest':manifest()
    elif sys.argv[1]=='pack':pack(Path(sys.argv[2]))
    elif sys.argv[1]=='verify':verify()
    else:raise SystemExit('manifest | verify | pack file.zip')
