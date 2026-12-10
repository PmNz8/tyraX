"""Assemble the small analysis delivery from committed evidence and the frozen SDK kit."""
from restore7 import verify,load,native,D,PIN,digest,Path,json,sys,zipfile,subprocess
def encode(obj):return (json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def git(*args):return subprocess.check_output(['git',*args],cwd=D)
def check(path):
    with zipfile.ZipFile(path) as z:
        info=json.loads(z.read('MANIFEST.json'));files=info['files']
        assert len(z.namelist())==len(files)+1 and set(z.namelist())==set(files)|{'MANIFEST.json'}
        for name,expected in files.items():
            body=z.read(name)
            assert len(body)==expected['bytes'] and digest(body)==expected['sha256'],name
        meta=json.loads(z.read('PACKAGE.json'))
        assert info['head']==meta['head'] and meta['base']==PIN
        assert digest(z.read('large-maps-7/builds/dvd/H6.elf'))==meta['disc']['files']['TYRAX.ELF']['sha256']
        print('Verified',len(files),'payloads',info['head'],path.stat().st_size,'bytes')
def pack(target,report,previous):
    assert not target.exists() and not Path(str(target)+'.sha256').exists()
    assert native.sha(previous)=='a29b5fcee0ca0e6094b789bb290e731a21345c8b9101ef8899e0bf9fb9d1d652'
    assert not git('status','--porcelain','--','.')
    db=verify();head=git('rev-parse','HEAD').decode().strip()
    assert head.encode() in report.read_bytes()
    meta=dict(head=head,base=PIN,pr='https://github.com/PmNz8/tyraX/pull/15',
        source='https://github.com/PmNz8/tyraX/tree/'+head+'/experiments/heightmap-2m/large-maps-7',
        builds='large-maps-7/results/SOURCES.json',instructions='large-maps-7/RESUME.md',report='RAPORT_PL.md',
        archive6=native.sha(previous),disc=db['disc'],master=dict(asset=856443757,release=475565552,files=db['master']))
    files={}
    with zipfile.ZipFile(target,'x') as out:
        def add(name,body):
            assert name not in files
            files[name]=dict(bytes=len(body),sha256=digest(body))
            kind=zipfile.ZIP_STORED if name.endswith(('.mp4','.gz','.zip'))else zipfile.ZIP_DEFLATED
            out.writestr(zipfile.ZipInfo(name),body,compress_type=kind,compresslevel=6 if kind else None)
        for name in git('ls-files','-z','--','.').decode().split('\0'):
            if name:add('large-maps-7/'+name,(D/name).read_bytes())
        with zipfile.ZipFile(previous) as old:
            assert json.loads(old.read('PACKAGE.json'))['head']==PIN
            for name in sorted(old.namelist()):
                if name in ('PACKAGE.json','MANIFEST.json','RAPORT_PL.md'):continue
                if name.startswith('large-maps-6/results/'):
                    if name.count('/')>2 and not name.startswith('large-maps-6/results/bench/Both-all-check/'):continue
                    if name.count('/')==2 and name.split('/')[-1] not in ('PC.json','SOURCES.json','build-sources.zip','ee-sources.zip','QUALITY.md','MEMORY.md','B.md','A.md'):continue
                add(name,old.read(name))
        add('RAPORT_PL.md',report.read_bytes())
        add('PACKAGE.json',encode(meta))
        out.writestr(zipfile.ZipInfo('MANIFEST.json'),encode(dict(files=files,head=head)),compress_type=zipfile.ZIP_DEFLATED)
    check(target)
    Path(str(target)+'.sha256').write_bytes((native.sha(target)+'  '+target.name+'\n').encode())
if __name__=='__main__':
    args=[Path(x).resolve() for x in sys.argv[2:]]
    if sys.argv[1]=='verify':check(*args)
    elif sys.argv[1]=='pack':pack(*args)
    else:raise SystemExit('verify ZIP | pack ZIP REPORT STAGE6-ZIP')
