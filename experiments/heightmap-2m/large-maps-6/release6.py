"""Prove the source, media and binary relationships, then create a self-verifying small delivery."""
from rebuild6 import *
import subprocess,gzip
from collections import Counter
R=D/'results';A=D.parent/'large-maps-4';B=D.parent/'large-maps-5'
ROOT='experiments/heightmap-2m/large-maps-6/'
sha=native.sha
def git(*args):return subprocess.check_output(['git',*args],cwd=D)
def load(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def digest(body):return hashlib.sha256(body).hexdigest()
def encode(obj):return (json.dumps(obj,indent=2,ensure_ascii=False,sort_keys=True)+'\n').encode()
def rel(p):return p.relative_to(D).as_posix()
def pin(host):
    from pc6 import source as code
    inputs=load(D/'plan.json');base=inputs['base']
    body=dict(base=base,baselineGuest=inputs['eeSource'],baselineArchive='bb73b50673cce710f4445afbd5975918826f815a53a13797e7a469ad4afdcbd0',
        master=dict(asset=856443757,release=475565552,tag='h2-large-maps-master-1',files=load(R/'preflight.json')['master']),
        disc=load(D/'game/disc.json'),sources=['results/ee-sources.zip','results/build-sources.zip'],
        integrationCommit='724000ce72e9e3176f543a7e05fbfc0377a68b38',pc=dict(key=code(),dll=sha(host/'c1/engine.dll'),observer=sha(host/'resolve.dll'),
        compiler=sha(Path(shutil.which('g++'))),driver=sha(D/'pc6.py'),controls={p.name:sha(p)for p in (host/'control').glob('*.dll')}),
        runner={p.name:sha(p)for p in [A/'guest.py',A/'benchmark-profile.ini',A/'ee_build.py',A/'collect.py',B/'native.py',B/'verify5.py']})
    assert (host/'c1/d2.txt').read_text()==code()
    builds={};observations={};pc={}
    for path in [*sorted((R/'bench').glob('*/build.json')),*sorted((R/'profiles').glob('*/build.json')),*sorted((D/'game').glob('*/build.json'))]:
        fol=path.parent;key=rel(fol);obj=load(path)
        assert sha(input_for(fol))==obj['input']
        for k,h in obj['source'].items():assert digest(source(k,h))==h
        elf=fol/('H6.elf' if 'main'in obj else 'H5.elf')
        if elf.exists():assert sha(elf)==obj['elf']
        builds[key]=dict(receipt=sha(path),source=obj['source'],elf=obj['elf'],included=elf.exists(),
            mode=obj['mode'],scope=obj['scope'],validation=obj['validation'],input=rel(input_for(fol)),inputHash=obj['input'])
        if 'main'not in obj:
            assert load(fol/'run.json')['elf']==obj['elf']
            data=load(fol/'measure.json.gz')
            assert data['build']==sha(path)
            observations[key]=dict(build=key,rows=len(data['rows']),raw=sha(fol/'H4.bin'),launch=sha(fol/'run.json'))
    assert body['disc']['files']['TYRAX.ELF']['sha256']==builds['game/time']['elf']
    for path in [*sorted((R/'runtime').glob('*/run.json')),*sorted((R/'deferred').glob('*/run.json'))]:
        fol=path.parent;info=load(path)
        arm='deferred'if path.parent.parent.name=='deferred'else 'check'if fol.name.startswith('check')else 'time'
        assert info['elf']==builds['game/'+arm]['elf'] and info['disc']==body['disc']['sha256']
        entry=dict(build='game/'+arm,input=info['config'],launch=sha(path),image=info['disc'],hostfs=info['hostfs'])
        if (fol/'H6.bin.gz').exists():
            assert (fol/'H6.cfg').read_text().strip()==info['config']
            entry.update(raw=sha(fol/'H6.bin.gz'),end=sha(fol/'H6.done'))
        else:assert not info['hostfs']and 'H6 play frame=900'in (fol/'guest.txt').read_text()
        observations[rel(fol)]=entry
    for f in (R/'pc/raw').glob('*.json.gz'):
        x=load(f);assert x['code']==code()
        pc[f.name]=dict(trial=x['id'],reference=x['reference'],c1=x['control'],d2=x['stage5'],rows=len(x['trace']['crc']),sha256=sha(f))
    assert len(pc)==50 and len(builds)==19 and len(observations)==68,(len(pc),len(builds),len(observations))
    body.update(builds=builds,runs=observations,host=pc)
    (R/'SOURCES.json').write_bytes(encode(body))
    print(len(builds),'builds,',len(observations),'emulator receipts,',len(pc),'host controls')
def check(z):
    index=json.loads(z.read('MANIFEST.json'));files=index['files']
    assert len(z.namelist())==len(files)+1 and set(z.namelist())==set(files)|{'MANIFEST.json'}
    for name,item in files.items():
        data=z.read(name)
        assert len(data)==item['bytes']and digest(data)==item['sha256'],name
    print(len(files),'payloads verified for',index['head'])
def pack(target,report):
    assert not git('status','--porcelain','--','.')
    assert not target.exists() and not Path(str(target)+'.sha256').exists()
    head=git('rev-parse','HEAD').decode().strip()
    meta=dict(head=head,base=load(D/'plan.json')['base'],pr='https://github.com/PmNz8/tyraX/pull/14',
              source='https://github.com/PmNz8/tyraX/tree/'+head+'/'+ROOT,
              builds='large-maps-6/results/SOURCES.json',disc=load(D/'game/disc.json'))
    files={}
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        def add(name,data):
            assert name not in files
            files[name]=dict(bytes=len(data),sha256=digest(data))
            z.writestr(name,data)
        for f in git('ls-files','-z','--','.').decode().split('\0'):
            if f:add('large-maps-6/'+f,(D/f).read_bytes())
        for i in range(1,6):
            stage=D.parent/('large-maps-'+str(i))
            for f in sorted(stage.iterdir()):
                if f.is_file()and f.suffix in ('.py','.cpp','.hpp','.json','.ini','.h'):
                    add(stage.name+'/'+f.name,f.read_bytes())
        for name in ['large-maps-1/data/pages.json','large-maps-1/data/master.json','large-maps-4/ee/build.json',
            'large-maps-4/results/ee/run.json','large-maps-5/results/SOURCES.json','large-maps-5/RESUME.md',
            'large-maps-5/ee/replay.json.gz','large-maps-5/results/reserve/ee/replay.json.gz']:
            add(name,(D.parent/name).read_bytes())
        for name in ['iso9660.hpp','iso9660.cpp']:add('large-maps-6/kit/'+name,git('show',meta['base']+':src/'+name))
        root=D.parents[2]/'vendor/tyra/engine/inc'
        for f in sorted(root.rglob('*')):
            if f.is_file():add('large-maps-4/kit/inc/'+f.relative_to(root).as_posix(),f.read_bytes())
        with zipfile.ZipFile(D.parent/'stage4/results/game.zip') as archive:
            lib=archive.read('stage4/links_bounds/build/libtyra.a')
            assert digest(lib)==native.LIB;add('large-maps-4/kit/libtyra.a',lib)
        for name in ['LICENSE','LICENSE-EXCEPTION.md','THIRD-PARTY-LICENSES.md','vendor/tyra/LICENSE']:
            add(name,git('show',head+':'+name))
        add('RAPORT_PL.md',report.read_bytes())
        add('PACKAGE.json',encode(meta))
        z.writestr('MANIFEST.json',encode(dict(**meta,files=files)))
    with zipfile.ZipFile(target)as z:check(z)
    result=sha(target)
    Path(str(target)+'.sha256').write_bytes((result+'  '+target.name+'\n').encode())
    print(target,target.stat().st_size,result)
if __name__=='__main__':
    command=sys.argv[1]
    if command=='pin':pin(Path(sys.argv[2]))
    elif command=='pack':pack(*map(Path,sys.argv[2:4]))
    else:
        assert command=='verify'
        with zipfile.ZipFile(sys.argv[2]) as z:check(z)
