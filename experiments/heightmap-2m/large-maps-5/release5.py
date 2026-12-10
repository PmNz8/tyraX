"""Pin every generation and ship the recorded stage, plus the small offline runner."""
from pathlib import Path
import hashlib,json,subprocess,sys,zipfile,shutil,gzip
D=Path(__file__).resolve().parent
S4=D.parent/'large-maps-4'
OUT=D/'results'
ROOT='experiments/heightmap-2m/large-maps-5/'
def git(*args):return subprocess.check_output(['git',*args],cwd=D)
def sha(data):return hashlib.sha256(data).hexdigest()
def load(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def encode(info):return (json.dumps(info,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def revision(short):return git('rev-parse',short).decode().strip()
def blob(commit,name):return git('show',commit+':'+ROOT+name)
def pin(work):
    base=load(D/'plan.json')['base'];freeze=load(S4/'MANIFEST.json')
    intro=revision('a1a78333');host=revision('dc30e7a0');chosen=revision('a38189a9')
    assert load(D/'ee/replay.json.gz')['fixture']==sha(blob(intro,'tape.py'))
    assert load(D/'ee/replay.json.gz')['plan']==sha(blob(intro,'plan.json'))
    assert load(OUT/'reserve/ee/replay.json.gz')['driver']==sha(blob(host,'reserve5.py'))
    assert load(OUT/'frozen/run.json')['elf']==sha((S4/'ee/H4.elf').read_bytes())
    for name in ['pc5.py','negative5.py','topology.cpp','bridge.cpp','coverage.hpp','config.hpp','picker.hpp',
                 'surface.hpp','budget.hpp','visibility.hpp','prefix.hpp','numbers.hpp','plan.json']:
        assert blob(host,name)==(D/name).read_bytes()
    from pc5 import source
    assert (work/'c1/d2.txt').read_text()==source()
    builds={};verified=set()
    for path in [*sorted((OUT/'native').iterdir()),*sorted((OUT/'reserve/native').iterdir()),OUT/'rejected-rounding']:
        name=path.name;tag=name.split('-')[0]
        commit=revision('d19b7d13' if tag in ('C','M','L') else '20594af8' if tag in ('V','R','P')
                        else '07633d50' if tag in ('D1','Float') else 'e22d7f27' if '-screen-' in name or tag=='rejected' else chosen)
        rec=load(path/'build.json')
        for f,digest in rec['source'].items():
            if (commit,f,digest) not in verified:
                assert sha(blob(commit,f))==digest,(name,f)
                verified.add((commit,f,digest))
        run=load(path/'run.json')
        assert run['elf']==rec['elf']
        inputFile=D/('results/reserve/ee/replay.bin' if '-long-' in name else 'ee/replay.bin')
        assert sha(inputFile.read_bytes())==rec['input']
        builds[path.relative_to(D).as_posix()]=dict(source=commit,build=sha((path/'build.json').read_bytes()),
            inputs=inputFile.relative_to(D).as_posix(),inputSHA256=rec['input'],elf=rec['elf'],
            settings=sha((path/'run.json').read_bytes()),binaryLog=sha((path/'H4.bin').read_bytes()),
            state='rejected at walk 283' if tag=='rejected' else 'diagnostic' if tag=='Float' else 'verified')
    meta=dict(base=base,baselinePull=12,baselineArchive=dict(bytes=60795339,entries=709,
              sha256='c5204d488501b875afc6236462ec8560fc1787ed4cfc7d365325521beca2a2cc'),
              legacyELF=load(OUT/'frozen/run.json')['elf'],baselineFiles='large-maps-4',
              mainInput= intro,captureValley=host,buildValley=chosen,
              pc=dict(commit=host,source=source(),dll=sha((work/'c1/engine.dll').read_bytes()),
                      compiler=sha(Path(shutil.which('g++')).read_bytes()),
                      flags='-std=c++17 -O3 -DH5_MODE=8 -Wall -Wextra -ffp-contract=off -static -shared topology.cpp'),
              dependencies={k:freeze[k]for k in ['release','masterAsset','tag','omitted','base','stage2','renderer']},
              builds=builds)
    (OUT/'SOURCES.json').write_bytes(encode(meta))
    print('Verified',len(builds),'receipts against',len(verified),'source blobs')
def check(z):
    index=json.loads(z.read('MANIFEST.json'))
    files=index['files']
    assert len(z.namelist())==len(files)+1 and set(z.namelist())==set(files)|{'MANIFEST.json'}
    for name,record in files.items():
        data=z.read(name)
        assert len(data)==record['bytes'] and sha(data)==record['sha256'],name
    print(len(files),'payloads verified for',index['head'])
def pack(target,report):
    assert not git('status','--porcelain','--','.')
    assert not target.exists() and not Path(str(target)+'.sha256').exists()
    head=revision('HEAD')
    meta=dict(head=head,base=load(D/'plan.json')['base'],pr='https://github.com/PmNz8/tyraX/pull/13',
              source='https://github.com/PmNz8/tyraX/tree/'+head+'/'+ROOT,
              builds='large-maps-5/results/SOURCES.json')
    files={}
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        def add(name,data):
            assert name not in files
            files[name]=dict(bytes=len(data),sha256=sha(data))
            z.writestr(name,data)
        for f in git('ls-files','-z','--','.').decode().split('\0'):
            if f:add('large-maps-5/'+f,(D/f).read_bytes())
        for f in ['guest.py','ee_build.py','benchmark-profile.ini','collect.py','ee/build.json',
                  'ee/H4.elf','ee/replay.bin','ee/replay.json.gz','EE_METHOD.md','MANIFEST.json',
                  'results/ee/measure.json.gz','results/ee/run.json']:
            p=S4/f;data=p.read_bytes()
            assert data==git('show',meta['base']+':'+ROOT.replace('maps-5','maps-4')+f)
            add('large-maps-4/'+f,data)
        for name in ['LICENSE','LICENSE-EXCEPTION.md','THIRD-PARTY-LICENSES.md','vendor/tyra/LICENSE']:
            add(name,git('show',head+':'+name))
        add('RAPORT_PL.md',report.read_bytes())
        add('PACKAGE.json',encode(meta))
        z.writestr('MANIFEST.json',encode(dict(**meta,files=files)))
    with zipfile.ZipFile(target)as z:check(z)
    digest=sha(target.read_bytes())
    Path(str(target)+'.sha256').write_bytes((digest+'  '+target.name+'\n').encode())
    print(target,target.stat().st_size,digest)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='pin':pin(Path(sys.argv[2]))
    elif mode=='pack':pack(*map(Path,sys.argv[2:4]))
    else:
        assert mode=='verify'
        with zipfile.ZipFile(sys.argv[2])as z:check(z)
