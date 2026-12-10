"""Assemble the small analysis delivery from committed evidence and the frozen SDK kit."""
from restore8 import verify,load,native,D,PIN,digest,Path,json,sys,zipfile,subprocess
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
        assert digest(z.read('large-maps-8/builds/dvd/H6.elf'))==meta['disc']['files']['TYRAX.ELF']['sha256']
        print('Verified',len(files),'payloads',info['head'],path.stat().st_size,'bytes')
def pack(target,report,previous):
    assert not target.exists() and not Path(str(target)+'.sha256').exists()
    assert native.sha(previous)=='5549dad0827513877195b2ffbe837bcb0bffcfed1841c738321350b3eb655a67'
    assert not git('status','--porcelain','--','.')
    db=verify();head=git('rev-parse','HEAD').decode().strip()
    assert head.encode() in report.read_bytes()
    meta=dict(head=head,base=PIN,kind='analysis',pr='https://github.com/PmNz8/tyraX/pull/16',
        source='https://github.com/PmNz8/tyraX/tree/'+head+'/experiments/heightmap-2m/large-maps-8',
        builds='large-maps-8/results/SOURCES.json',instructions='large-maps-8/RESUME.md',report='RAPORT_PL.md',
        archive7=native.sha(previous),disc=db['disc'],master=dict(asset=856443757,release=475565552,files=db['master']))
    files={}
    with zipfile.ZipFile(target,'x') as out:
        def add(name,body):
            assert name not in files
            files[name]=dict(bytes=len(body),sha256=digest(body))
            kind=zipfile.ZIP_STORED if name.endswith(('.mp4','.gz','.zip'))else zipfile.ZIP_DEFLATED
            out.writestr(zipfile.ZipInfo(name),body,compress_type=kind,compresslevel=6 if kind else None)
        for name in git('ls-files','-z','--','.').decode().split('\0'):
            if not name:continue
            if name.endswith(('.mp4','.xyz.gz','.elf')) and name!='builds/dvd/H6.elf':continue
            if name.startswith(('results/pc/raw/','results/pc/film/')):continue
            if name.endswith('H6.bin.gz')and name.startswith(('results/check/','results/pin/control/flight-2','results/pin/control/flight-3')):continue
            if name.startswith('results/replay/')and name.endswith('.gz'):continue
            add('large-maps-8/'+name,(D/name).read_bytes())
        with zipfile.ZipFile(previous) as old:
            assert json.loads(old.read('PACKAGE.json'))['head']==PIN
            for name in sorted(old.namelist()):
                if name in ('PACKAGE.json','MANIFEST.json','RAPORT_PL.md','CZYTAJ.txt'):continue
                if name.startswith('large-maps-7/'):
                    if any(name.startswith('large-maps-7/results/final/'+route+'/') for route in ['pressure','flight-1','traverse-1']) and name.endswith(('H6.done','H7.sum')):
                        add(name,old.read(name))
                        continue
                    if name.count('/')>1 and name not in ('large-maps-7/results/SOURCES.json','large-maps-7/results/detail.json',
                        'large-maps-7/results/timing.json','large-maps-7/results/memory.json','large-maps-7/results/gs.json',
                        'large-maps-7/results/SCREEN.md','large-maps-7/results/final/pressure/H6.bin.gz',
                        'large-maps-7/results/final/flight-1/H6.bin.gz','large-maps-7/results/final/traverse-1/H6.bin.gz'):continue
                elif '/results/' in name or '/game/' in name:continue
                if name.endswith(('.elf','.mp4')):continue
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
    else:raise SystemExit('verify ZIP | pack ZIP REPORT STAGE7-ZIP')
