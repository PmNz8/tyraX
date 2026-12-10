"""Build the standalone EE executable using the SDK and the archived links+bounds library."""
import os,hashlib,subprocess,sys,zipfile,shutil,json,re
from pathlib import Path
D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
LIB='2b192160d8d4a708aa30915cba29da0641a8f9edb935a644a28708de762f8bc0'
OLD=D.parent/'large-maps-4'
sys.path.insert(0,str(OLD))
from ee_build import setup
from guest import run as launch
TAGS=['C','M','L','V','R','P','D1','Float','D2']
SCOPES=['screen','short','long','all']
SOURCES='h5.cpp config.hpp adapter.hpp picker.hpp budget.hpp surface.hpp visibility.hpp numbers.hpp prefix.hpp native.py'.split()
def build(work,mode,scope,check,elf):
    work.mkdir(parents=True,exist_ok=True)
    sdk,inc,lib,tool=setup(work);sdkroot=sdk/'ps2sdk'
    source=D/'h5.cpp'
    shutil.copyfile(D/'ee/replay.bin',work/'input.bin')
    gcc=tool('g++')
    flags=['-std=gnu++20','-D_EE','-G0','-Wall','-O3','-ffp-contract=off','-Wno-attributes=tyra::','-fno-access-control']
    flags+=['-I'+i.as_posix() for i in [inc,sdkroot/'ee/include',sdkroot/'common/include',sdkroot/'ports/include',work,D]]
    flags+=[f'-DH5_MODE={mode}',f'-DH5_SCOPE={scope}',f'-DH5_VALIDATE={check}']
    link=['-T' +(sdkroot/'ee/startup/linkfile').as_posix(),'-L'+(sdkroot/'ee/lib').as_posix(),'-L'+(sdkroot/'ports/lib').as_posix(),
          '-O3','-Wl,-zmax-page-size=128','-Wl,-Map,h4.map','-L'+lib.parent.as_posix()]
    libs='tyra eedebug stdc++ dma packet2 graph draw math3d png debug z pad kbd mouse audsrv ps2snd patches cdvd'.split()
    link+=['-l'+s for s in libs]
    if check:
        link[:0]=['-Wl,--wrap=_ZN4Tyra9Vif1Queue'+s for s in ('6submitEPKvjPb','11submitOwnedEPKvjPb','7waitForEj')]
    def run(*cmd):
        output=subprocess.run(cmd,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if output.returncode:raise RuntimeError(output.stdout.decode(errors='replace')[-3500:])
        return output.stdout
    def report(*cmd):return run(*cmd).decode(errors='replace')
    (work/'compile.log').write_bytes(run(gcc,*flags,'-fstack-usage','-MMD','-c',str(source),'-o','h4.o'))
    (work/'link.log').write_bytes(run(gcc,'h4.o',*link,'-o','h4.sym'))
    run(tool('strip'),'--strip-all','h4.sym','-o',str(elf))
    for title,cmd in dict(size=('size','-A'),symbols=('nm','--print-size','--size-sort','-C'),listing=('objdump','-drC'),layout=('readelf','-l')).items():
        (work/(title+'.txt')).write_bytes(run(tool(cmd[0]),*cmd[1:],'h4.sym'))
    names=['ee/startup/linkfile','ee/include/timer.h','ee/include/kernel.h']+['ee/lib/lib'+s+'.a' for s in libs[1:]]
    desc=dict(gcc=report(gcc,'--version').splitlines()[0],compiler=sha(Path(gcc)),version=(sdk/'.ps2dev-base').read_text().strip(),
        compilerTarget=report(gcc,*flags[:6],'-Q','--help=target'),flags=flags,link=link,library=LIB,
        sdk={f:sha(sdkroot/f)for f in names if (sdkroot/f).exists()},elf=sha(elf),object=sha(work/'h4.o'),
        layout=(work/'layout.txt').read_text().split('Section to Segment')[0],
        sections=[line.split() for line in (work/'size.txt').read_text().splitlines() if line.startswith('.') and line.split()[-1]!='0'],
        headers=hashlib.sha256(b''.join(p.read_bytes()for p in sorted(inc.rglob('*')) if p.is_file())).hexdigest())
    base=json.loads((OLD/'ee/build.json').read_text())
    for name in ['gcc','compiler','version','library','sdk','headers','compilerTarget']:assert desc[name]==base[name],name
    assert desc['flags'][:8]==base['flags'][:8]
    desc.update(input=sha(work/'input.bin'),source={name:sha(D/name)for name in SOURCES},mode=mode,scope=scope,validation=check)
    print(desc['gcc'],desc['elf'],elf.stat().st_size)
    return desc
def label(tag,scope,check):
    return tag+'-'+scope+('-check'if check else '-time')
def execute(work,out,tag,scope,check):
    key=label(tag,scope,check);folder=work/'build'/key
    dst=out/key;dst.mkdir(parents=True,exist_ok=False)
    elf=dst/'H5.elf'
    receipt=build(folder,TAGS.index(tag),SCOPES.index(scope),check,elf)
    (dst/'build.json').write_text(json.dumps(receipt,indent=2)+'\n',newline='\n')
    trial=work/'boots'/key
    launch(elf.resolve(),trial.resolve(),timeout=1500)
    run=json.loads((trial/'run.json').read_text())
    frozen=json.loads((OLD/'results/ee/run.json').read_text())
    assert run.pop('elf')==receipt['elf'];frozen.pop('elf')
    assert run==frozen
    (dst/'run.json').write_text((trial/'run.json').read_text(),newline='\n')
    for f in ('H4.bin','H4.done'):shutil.copyfile(trial/'elf'/f,dst/f)
    lines=(trial/'emulog.txt').read_text(errors='replace').splitlines()
    keep=[x for x in lines if re.search('PCSX2 v[0-9]|Set GS CRTC configuration|StaPip|H4 (completed|mismatch)|Framebuffers|RendererCore3D initialized',x)]
    assert any('H4 completed' in x for x in keep)
    (dst/'guest.txt').write_text('\n'.join(keep)+'\n',newline='\n')
    print(key,'complete',flush=True)
if __name__=='__main__':
    work,out=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    for key in sys.argv[3:]:
        tag,scope,which=key.split('-')
        assert which in ('time','check')
        execute(work,out,tag,scope,int(which=='check'))
