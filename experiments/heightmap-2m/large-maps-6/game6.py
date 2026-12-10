"""Build the runtime with the same renderer, SDK and flags as the isolated study."""
from pathlib import Path
import sys,shutil,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'large-maps-5'))
import native
def build(work,out,main,mode,check,scope=3):
    assert not out.exists()
    src=work/'src';(src/'ee').mkdir(parents=True,exist_ok=True)
    names=sorted([f.name for f in D.glob('*.hpp')])+[main,'game6.py']
    for name in names:shutil.copyfile(D/name,src/name)
    shutil.copyfile(D/main,src/'h5.cpp')
    shutil.copyfile(D/'media/base.f32',src/'ee/replay.bin')
    assert native.sha(src/'ee/replay.bin')=='a8ddff322b2bdc91a3b8dc9af7d2e8adfd6e25092b4388c36fda26975c220855'
    native.D=src;native.SOURCES=names
    out.mkdir(parents=True)
    rec=native.build(work,mode,scope,check,out/'H6.elf')
    rec['main']=main
    (out/'build.json').write_text(json.dumps(rec,indent=2)+'\n',newline='\n')
if __name__=='__main__':build(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],*map(int,sys.argv[4:]))
