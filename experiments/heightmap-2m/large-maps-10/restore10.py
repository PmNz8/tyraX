"""Verify measured translation units, rebuild their payload and check the stripped ELF."""
from build10 import D,N,OLD,native,save,sha,os,sys,subprocess,Path,shutil,json
import hashlib,zipfile,io
from functools import lru_cache
R=D/'results'
W=Path(os.environ.get('H2WORK','work')).resolve()
MEDIA=Path(os.environ.get('H9_MEDIA',W/'media')).resolve()
def load(p):return json.loads(p.read_bytes())
def digest(body):return hashlib.sha256(body).hexdigest()
def payload(rec):
    base=(OLD/'media/base.f32').read_bytes()
    assert len(base)==66564 and digest(base)=='a8ddff322b2bdc91a3b8dc9af7d2e8adfd6e25092b4388c36fda26975c220855'
    scene=(MEDIA/'scene.bin').read_bytes() if rec['render'] else b''
    if scene:assert digest(scene)==rec['scene']==load(R/'pin.json')['scene']
    bundle=base+bytes(60)+scene
    assert digest(bundle)==rec['input']
    return bundle
@lru_cache(None)
def version(commit,paths):
    raw=subprocess.check_output(['git','-c','core.autocrlf=false','archive','--format=zip',commit,'--',*paths],cwd=D.parent)
    with zipfile.ZipFile(io.BytesIO(raw))as z:return {k:z.read(k) for k in paths}
def record():
    old=load(N/'results/SOURCES.json')
    forms={};blobs={};runs={}
    for f in sorted((W/'builds').glob('*/build.json')):
        rec=load(f);arm=f.parent.name;src=W/'build'/arm/'src'
        if arm in ('pin-proof','pin-terrain'):continue
        baseline=arm.startswith('pin-')
        if baseline:assert old['builds'][arm[4:]]['elf']==rec['elf']
        assert rec['elf']==sha(f.parent/'H6.elf')
        dst=R/arm;dst.mkdir(exist_ok=True)
        for k in ('build.json','map.json'):shutil.copyfile(f.parent/k,dst/k)
        payload(rec)
        commit=old['builds'][arm[4:]]['commit'] if baseline else rec['revision']
        git=version(commit,tuple(sorted(rec['sourcePaths'].values())))
        for k,h in rec['source'].items():
            b=git[rec['sourcePaths'][k]]
            if k=='config.hpp':b=rec['preamble'].encode()+b
            assert digest(b)==h and (baseline or h==sha(src/k)),(commit,k,h,digest(b))
            blobs[h+'/'+k]=b
        forms[arm]=dict(commit=commit,headAtBuild=rec['revision'],receipt=sha(f),layout=sha(dst/'map.json'),
              source=rec['source'],elf=rec['elf'],logger=rec['logger'],validation=rec['validation'],input=rec['input'],scene=rec['scene'])
    with zipfile.ZipFile(R/'source.zip','w')as z:
        for k,b in sorted(blobs.items()):z.writestr(zipfile.ZipInfo(k),b,compress_type=zipfile.ZIP_DEFLATED)
    discs={'stage9':load(N/'results/play/disc.json')}
    dvd=Path(os.environ['H10_DISC']).with_suffix('.json')
    discs['play']=load(dvd)
    assert discs['play']['files']['TYRAX.ELF']['sha256']==forms['play']['elf']
    assert discs['play']['files']['PAGES.BIN']['sha256']==discs['stage9']['files']['PAGES.BIN']['sha256']
    save(R/'play/disc.json',discs['play'])
    for p in sorted(R.rglob('run.json')):
        key=p.parent.relative_to(R);arm=key.parts[0];info=load(p)
        build=forms[arm]
        assert info['elf']==build['elf'],key
        disc=next(k for k,v in discs.items() if v['sha256']==info['disc'])
        if info['config']=='disc':assert not info['hostfs'] and info['elf']==discs[disc]['files']['TYRAX.ELF']['sha256']
        runs[key.as_posix()]=dict(disc=disc,elf=info['elf'],config=info['config'],receipt=sha(p),
            raw={f.name:sha(f)for f in sorted(p.parent.iterdir())if f.is_file()and f.name!='run.json'})
    save(R/'SOURCES.json',dict(archive=sha(R/'source.zip'),builds=forms,discs=discs,runs=runs,
        stage9Handoff='41a219ce09ceb56af2e3d62bc493d2d8b029c6dc',stage9Runtime='b192ebd6fefd131bd0816791c673c55b5ef399da'))
def verify(lite=False):
    index=load(R/'SOURCES.json');assert sha(R/'source.zip')==index['archive']
    with zipfile.ZipFile(R/'source.zip')as z:
        for name in z.namelist():assert digest(z.read(name))==name.split('/')[0]
        for arm,b in index['builds'].items():
            f=R/arm/'build.json';assert sha(f)==b['receipt'] and sha(R/arm/'map.json')==b['layout']
            rec=load(f);assert b['source']==rec['source'] and b['elf']==rec['elf']
            for name,h in b['source'].items():assert h+'/'+name in z.namelist()
            if (MEDIA/'scene.bin').exists() or not lite:payload(rec)
            elf=W/'builds'/arm/'H6.elf'
            if elf.exists():assert b['elf']==sha(elf)
    for k,b in index['runs'].items():
        folder=R/k
        assert sha(folder/'run.json')==b['receipt']
        for name,h in b['raw'].items():
            if not lite or (folder/name).exists():assert sha(folder/name)==h,(k,name)
    print('Verified',len(index['builds']),'source snapshots and',len(index['runs']),'receipts',flush=True)
    return index
def restore(arm,folder,index):
    b=index['builds'][arm];rec=load(R/arm/'build.json')
    src=folder/'src';src.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(R/'source.zip')as z:
        for name,h in b['source'].items():(src/name).write_bytes(z.read(h+'/'+name))
    shutil.copyfile(src/'game.cpp',src/'h5.cpp')
    (folder/'input.bin').write_bytes(payload(rec))
    sdk,inc,lib,tool=native.setup(folder);ee=sdk/'ps2sdk'
    gcc=tool('g++')
    assert sha(Path(gcc))==rec['compiler'] and sha(lib)==rec['library']
    for name,h in rec['sdk'].items():assert sha(ee/name)==h
    assert digest(b''.join(p.read_bytes()for p in sorted(inc.rglob('*')) if p.is_file()))==rec['headers']
    includes=[inc,ee/'ee/include',ee/'common/include',ee/'ports/include',folder,src]
    flags=[];i=0
    for v in rec['flags']:
        if v.startswith('-I'):
            f=includes[i];i+=1
            flags.append('-I'+f.as_posix())
            if i==6:flags.append('-fmacro-prefix-map='+str(f)+'='+str(Path(v[2:])))
            if i==1:flags.append('-fmacro-prefix-map='+f.as_posix()+'='+v[2:])
        else:flags.append(v)
    assert i==len(includes)
    link=[];dirs=iter([ee/'ee/lib',ee/'ports/lib',lib.parent])
    for v in rec['link']:
        if v.startswith('-L'):v='-L'+next(dirs).as_posix()
        if v.startswith('-T'):v='-T'+(ee/'ee/startup/linkfile').as_posix()
        link.append(v)
    subprocess.run([gcc,*flags,'-fstack-usage','-MMD','-c',str(src/'h5.cpp'),'-o','h4.o'],cwd=folder,check=True)
    subprocess.run([gcc,'h4.o',*link,'-o','h4.sym'],cwd=folder,check=True)
    elf=folder/'H6.elf'
    subprocess.run([tool('strip'),'--strip-all','h4.sym','-o',str(elf)],cwd=folder,check=True)
    got=sha(elf);assert got==rec['elf'],(arm,got,rec['elf'])
    save(folder/'rebuilt.json',dict(arm=arm,sourceCommit=b['commit'],expected=b['elf'],elf=got,flags=flags,link=link))
    shutil.copyfile(R/arm/'build.json',folder/'build.json')
    print(arm,got,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='record':record()
    index=verify('--analysis'in sys.argv)
    if sys.argv[1]not in ('record','verify'):
        arms=index['builds'] if sys.argv[1]=='all' else sys.argv[1].split(',')
        for k in arms:restore(k,Path(sys.argv[2]).resolve()/k,index)
