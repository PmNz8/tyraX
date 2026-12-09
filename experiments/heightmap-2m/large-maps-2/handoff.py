"""Versioned PC-only archive. No GitHub writes, large assets or binaries from the build directory."""
from pathlib import Path
import json,sys,hashlib,subprocess,zipfile,gzip
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
OLD=PARENT/'large-maps-1'
BASE='207bdeb68d378b1d77a05dff8a10d8646f3a7eef'
def sha(blob):return hashlib.sha256(blob).hexdigest()
def info(blob):return dict(bytes=len(blob),sha256=sha(blob))
def asjson(d):return (json.dumps(d,indent=2,ensure_ascii=False)+'\n').encode()
def read(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def git(*args):return subprocess.check_output(['git',*args],cwd=HERE).decode().strip()
def dependencies():
    for item in 'bench.py checks.py drive.py layout.py observe.py oracle.cpp pages.py routes.py simulation.py contract.json MODEL.md METHOD.md GATE.md REPORT.md README.md data/master.json data/pages.json data/lod_error.json'.split():
        yield OLD/item
    yield from sorted((OLD/'results/cameras').glob('*.json.gz'))
    for f in ('map.json','HEIGHT.BIN'):yield PARENT/'inputs'/f
def manifest():
    master=read(OLD/'data/master.json');pages=read(OLD/'data/pages.json')
    omitted={'gen/H2-32768.f32':master,'base.f32':pages['base'],'pages64.bin':pages['64'],'pages32.bin':pages['32']}
    data=dict(base=BASE,branch='codex/h2-large-maps-geometry',stage1='https://github.com/PmNz8/tyraX/pull/9',
        release='https://github.com/PmNz8/tyraX/releases/tag/untagged-0b3eec90c123d42a8773',
        masterAsset='https://api.github.com/repos/PmNz8/tyraX/releases/assets/856443757',
        tag='h2-large-maps-master-1',recovery='See RESUME.md for asset retrieval, the exact encoder and replay commands.',
        omitted={k:{field:t[field] for field in ('bytes','sha256')} for k,t in omitted.items()},
        previousZip=dict(filename='TyraX_H2_duze_mapy_etap1.zip',bytes=1084594213,
             sha256='6c68ec002fd6793f575e7620eaa544caf9e4c1cde36731044bfa5f5f31398bad'),
        versions=read(HERE/'results/proof.json.gz')['versions'],files={})
    # Explicit roots prevent accidental inclusion of downloads, code caches and build products.
    sources=[p for p in HERE.iterdir() if p.suffix in ('.md','.py','.cpp','.hpp','.json') and p.name!='MANIFEST.json']
    results=[p for p in (HERE/'results').rglob('*') if p.is_file() and p.suffix in ('.json','.gz','.png','.md')]
    for p in sorted([*dependencies(),*sources,*results]):
        data['files'][p.relative_to(PARENT).as_posix()]=info(p.read_bytes())
    (HERE/'MANIFEST.json').write_bytes(asjson(data))
    print(len(data['files']),'files')
def verify():
    m=read(HERE/'MANIFEST.json')
    for f,expected in m['files'].items():assert info((PARENT/f).read_bytes())==expected,f
    print('Verified',len(m['files']),'files, base',m['base'])
    return m
def pack(zipname):
    m=verify()
    assert not git('status','--porcelain','--','.', '../large-maps-1','../inputs')
    assert not git('diff','--name-only',BASE,'--','../large-maps-1','../inputs')
    rev=git('rev-parse','HEAD')
    prefix='experiments/heightmap-2m/'
    members=sorted([*m['files'],'large-maps-2/MANIFEST.json'])
    tracked=set(git('ls-files','--full-name','--','.', '../large-maps-1','../inputs').splitlines())
    assert all(prefix+f in tracked for f in members)
    assert not [f for f in tracked if f.startswith(prefix+'large-maps-2/') and f[len(prefix):] not in members]
    source='https://github.com/PmNz8/tyraX/tree/'+rev+'/'+prefix+'large-maps-2'
    package=asjson(dict(commit=rev,source=source,entry='large-maps-2/RAPORT_PL.md',instructions='large-maps-2/RESUME.md',
               manifest=info((HERE/'MANIFEST.json').read_bytes())))
    with zipfile.ZipFile(zipname,'x') as out:
        for f in [*members,'PACKAGE.json']:
            z=zipfile.ZipInfo(f,(2026,12,9,0,0,0));z.compress_type=zipfile.ZIP_DEFLATED
            out.writestr(z,package if f=='PACKAGE.json' else (PARENT/f).read_bytes())
    with zipfile.ZipFile(zipname) as z:
        assert not z.testzip() and sorted(z.namelist())==sorted([*members,'PACKAGE.json'])
        for f,record in m['files'].items():assert info(z.read(f))==record,f
        assert info(z.read('large-maps-2/MANIFEST.json'))==json.loads(package)['manifest']
    data=info(zipname.read_bytes())
    zipname.with_suffix('.zip.sha256').write_bytes((data['sha256']+'  '+zipname.name+'\n').encode())
    print(rev,data)
if __name__=='__main__':
    if sys.argv[1]=='manifest':manifest()
    elif sys.argv[1]=='pack':pack(Path(sys.argv[2]))
    elif sys.argv[1]=='verify':verify()
    else:raise SystemExit('manifest | verify | pack file.zip')
