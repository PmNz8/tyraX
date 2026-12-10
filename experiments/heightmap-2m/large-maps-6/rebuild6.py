"""Resolve the exact source of a recorded build by content, including archived experiments."""
from pathlib import Path
import sys,hashlib,zipfile,shutil,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'large-maps-5'))
import native
def source(name,digest):
    p=D/name
    if p.exists()and native.sha(p)==digest:return p.read_bytes()
    for path in ('ee-sources','build-sources'):
        with zipfile.ZipFile(D/('results/'+path+'.zip')) as z:
            address=digest+'/'+name
            if address in z.namelist():
                body=z.read(address);assert hashlib.sha256(body).hexdigest()==digest
                return body
    raise ValueError((name,digest))
def input_for(folder):
    if folder.parent.name=='game':return D/'media/base.f32'
    if folder.parent.name=='profiles':return folder.parent/'source/ee/replay.bin'
    return D/'ee/replay.bin'
def extract(folder,dst):
    desc=json.loads((folder/'build.json').read_text())
    folder_input=input_for(folder);assert native.sha(folder_input)==desc['input']
    (dst/'ee').mkdir(parents=True,exist_ok=False)
    for k,h in desc['source'].items():(dst/k).write_bytes(source(k,h))
    shutil.copyfile(folder_input,dst/'ee/replay.bin')
    if 'main'in desc:shutil.copyfile(dst/desc['main'],dst/'h5.cpp')
    return desc
def rebuild(folder,target):
    assert not target.exists()
    src=target/'src';desc=extract(folder,src)
    native.D=src;native.SOURCES=list(desc['source'])
    name='H6.elf'if 'main'in desc else 'H5.elf'
    got=native.build(target/'build',desc['mode'],desc['scope'],desc['validation'],target/name)
    (target/'build.json').write_text(json.dumps(got,indent=2)+'\n',newline='\n')
    print('ELF SHA-256 match',got['elf']==desc['elf'])
    for k in ('input','source','library','headers','compiler','sdk','mode','scope','validation'):assert got[k]==desc[k],k
    if got['elf']!=desc['elf']:
        print('A compiler path can be embedded in assertion strings. Preserve the new receipt as a different binary.')
if __name__=='__main__':rebuild(*[Path(p).resolve() for p in sys.argv[1:3]])
