"""Rebuild one archived guest from its checked byte inputs in a new directory."""
from sources8 import *
def verify(lite=False):
    index=load(R/'SOURCES.json')
    assert index['archive']==native.sha(R/'source.zip')
    with zipfile.ZipFile(R/'source.zip') as stash:
        for name in stash.namelist():assert digest(stash.read(name))==name.split('/')[0]
        for arm,x in index['builds'].items():
            f=D/x['receipt']
            assert native.sha(f)==x['receiptSha']
            if not lite or (D/x['path']).exists():assert native.sha(D/x['path'])==x['elf']
            assert digest(b''.join((D.parent/p).read_bytes()for p in x['input']))==x['inputSha']
            assert load(f)['source']==x['source']
            for name,h in x['source'].items():assert h+'/'+name in stash.namelist()
    for key,run in index['runs'].items():
        folder=R/key
        assert native.sha(folder/'run.json')==run['receipt'],key
        for name,h in run['raw'].items():
            p=folder/name
            if not lite or p.exists():assert native.sha(p)==h,(key,name)
    print('Verified',len(index['builds']),'build receipts and',len(index['runs']),'runs', 'with included files only' if lite else 'with all raw data')
    return index
def restore(arm,work,lite=False):
    index=verify(lite);x=index['builds'][arm];rec=load(D/x['receipt'])
    src=work/'src';work.mkdir(parents=True,exist_ok=False);src.mkdir()
    with zipfile.ZipFile(R/'source.zip') as archive:
        for name,h in x['source'].items():(src/name).write_bytes(archive.read(h+'/'+name))
    if arm!='replay':shutil.copyfile(src/'game.cpp',src/'h5.cpp')
    (work/'input.bin').write_bytes(b''.join((D.parent/p).read_bytes()for p in x['input']))
    sdk,inc,lib,tool=native.setup(work);ee=sdk/'ps2sdk'
    gcc=tool('g++')
    assert native.sha(Path(gcc))==rec['compiler']
    for name,h in rec['sdk'].items():assert native.sha(ee/name)==h
    assert digest(b''.join(p.read_bytes()for p in sorted(inc.rglob('*')) if p.is_file()))==rec['headers']
    includes=[inc,ee/'ee/include',ee/'common/include',ee/'ports/include',work,src]
    flags=[];i=0
    for v in rec['flags']:
        if v.startswith('-I'):
            f=includes[i];i+=1
            flags.append('-I'+f.as_posix())
            # GCC emits the original filename in assertion strings.
            if i==6:flags.append('-fmacro-prefix-map='+str(f)+'='+str(Path(v[2:])))
            if i==1:flags.append('-fmacro-prefix-map='+f.as_posix()+'='+v[2:])
        else:flags.append(v)
    assert i==len(includes)
    link=[];dirs=iter([ee/'ee/lib',ee/'ports/lib',lib.parent])
    for v in rec['link']:
        if v.startswith('-L'):v='-L'+next(dirs).as_posix()
        if v.startswith('-T'):v='-T'+(ee/'ee/startup/linkfile').as_posix()
        link.append(v)
    subprocess.run([gcc,*flags,'-fstack-usage','-MMD','-c',str(src/'h5.cpp'),'-o','h4.o'],cwd=work,check=True)
    subprocess.run([gcc,'h4.o',*link,'-o','h4.sym'],cwd=work,check=True)
    elf=work/Path(x['path']).name
    subprocess.run([tool('strip'),'--strip-all','h4.sym','-o',str(elf)],cwd=work,check=True)
    got=native.sha(elf)
    save(work/'rebuilt.json',dict(arm=arm,sourceCommit=x['commit'],expected=x['elf'],elf=got,flags=flags,link=link))
    print(arm,got)
    assert got==x['elf'],'ELF differs from the measured artifact'
if __name__=='__main__':
    if sys.argv[1]=='verify':verify('--analysis' in sys.argv)
    else:restore(sys.argv[1],Path(sys.argv[2]).resolve(),'--analysis'in sys.argv)
