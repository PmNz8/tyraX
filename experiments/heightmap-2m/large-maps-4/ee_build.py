"""Build the standalone EE executable using the SDK and the archived links+bounds library."""
import os,hashlib,subprocess,sys,zipfile,shutil,json,re
from pathlib import Path
D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
LIB='2b192160d8d4a708aa30915cba29da0641a8f9edb935a644a28708de762f8bc0'
def setup(work):
    sdk=Path(os.environ['PS2DEV']).resolve()
    inc=D.parents[2]/'vendor/tyra/engine/inc'
    lib=work/'libtyra.a'
    if (D/'kit').exists():
        inc=D/'kit/inc';lib=D/'kit/libtyra.a'
    if not lib.exists():
        with zipfile.ZipFile(D.parent/'stage4/results/game.zip') as z:
            lib.write_bytes(z.read('stage4/links_bounds/build/libtyra.a'))
    assert sha(lib)==LIB
    tools=sdk/'ee/bin'
    os.environ['PATH']=os.pathsep.join([os.environ['TYRAX_EE_RUNTIME'],str(tools),os.environ['PATH']])
    def tool(key):return str(tools/('mips64r5900el-ps2-elf-'+key+'.exe'))
    return sdk,inc,lib,tool
def build(work,source,elf):
    work.mkdir(parents=True,exist_ok=True)
    sdk,inc,lib,tool=setup(work);sdkroot=sdk/'ps2sdk'
    if source.name=='h4.cpp':
        shutil.copyfile(D/'ee/replay.bin',work/'input.bin')
        for header in ['picker.hpp','budget.hpp','surface.hpp']:
            body=(D/header).read_text()
            if header=='surface.hpp':
                body=body.replace('using I=std::int32_t;', 'using I=int;').replace('using U=std::uint32_t;', 'using U=unsigned;static_assert(sizeof(U)==4&&sizeof(I)==4);')
                body=body.replace('start(Camera c,','start(const Camera& c,')
                body=body.replace('auto a=std::chrono::steady_clock::now();','')
                body=re.sub(r'extras\[0\]\+=std::chrono::[^;]+;','',body)
                body=body.replace('I arithmetic=0;', 'I arithmetic=0;bool singleBounds=false;')
                assert body.count('if(arithmetic){')==1
                body=body.replace('if(arithmetic){','if(singleBounds){')
            (work/header).write_text(body,newline='\n')
    gcc=tool('g++')
    flags=['-std=gnu++20','-D_EE','-G0','-Wall','-O3','-ffp-contract=off','-Wno-attributes=tyra::','-fno-access-control']
    flags+=['-I'+i.as_posix() for i in [inc,sdkroot/'ee/include',sdkroot/'common/include',sdkroot/'ports/include',work,D]]
    link=['-T'+(sdkroot/'ee/startup/linkfile').as_posix(),'-L'+(sdkroot/'ee/lib').as_posix(),'-L'+(sdkroot/'ports/lib').as_posix(),
          '-O3','-Wl,-zmax-page-size=128','-Wl,-Map,h4.map','-L'+lib.parent.as_posix()]
    libs='tyra eedebug stdc++ dma packet2 graph draw math3d png debug z pad kbd mouse audsrv ps2snd patches cdvd'.split()
    link+=['-l'+s for s in libs]
    if source.name=='h4.cpp':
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
    print(desc['gcc'],desc['elf'],elf.stat().st_size)
    return desc
if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()/'ee'
    f=D/'ee'/'H4.elf';f.parent.mkdir(exist_ok=True)
    data=build(folder,D/'h4.cpp',f)
    (f.parent/'build.json').write_text(json.dumps(data,indent=2)+'\n',newline='\n')
