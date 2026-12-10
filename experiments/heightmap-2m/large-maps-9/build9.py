"""Build from the pinned guest library plus the exact supplied, converted resources."""
from pathlib import Path
import sys,os,subprocess,hashlib,shutil,json
D=Path(__file__).resolve().parent
E=D.parent/'large-maps-8'
sys.path.insert(0,str(E))
from build8 import layout,native,save,OLD,SEVEN
from assets9 import sha
def build(work,media,arm,log,policy=0,render=1,ids=0):
    out=work/'builds'/arm;folder=work/'build'/arm;src=folder/'src'
    assert not out.exists() and not folder.exists()
    (src/'ee').mkdir(parents=True)
    files={p.name:p for root in (OLD,SEVEN,E,D) for p in root.glob('*.hpp')}
    files.update({'game.cpp':D/'game.cpp','build9.py':D/'build9.py'})
    for k,p in files.items():shutil.copyfile(p,src/k)
    pre=f'#define H7_VARIANT 16179\n#define H7_LOG {log}\n#define H8_OPT 15\n#define H8_POLICY 4\n#define H8_FREEZE 0\n#define H9_RENDER {render}\n#define H9_POLICY {policy}\n'
    if ids:
        assert log==1 and render
        pre+='#define H9_IDS 1\n'
    (src/'config.hpp').write_bytes(pre.encode()+(src/'config.hpp').read_bytes())
    shutil.copyfile(src/'game.cpp',src/'h5.cpp')
    base=OLD/'media/base.f32';assert sha(base)=='a8ddff322b2bdc91a3b8dc9af7d2e8adfd6e25092b4388c36fda26975c220855'
    blob=media/'scene.bin'
    if render:assert sha(blob)==json.loads((D/'results/assets.json').read_bytes())['binary']['sha256']
    bundle=base.read_bytes()+bytes(60)+(blob.read_bytes() if render else b'')
    (src/'ee/replay.bin').write_bytes(bundle)
    native.D=src;native.SOURCES=sorted(files)
    out.mkdir(parents=True)
    rec=native.build(folder,12,3,int(log==2),out/'H6.elf')
    rec.update(variant=16179,opt=15,policy=policy,logger=log,render=render,preamble=pre,
        scene=sha(blob) if render else None,ids=bool(ids),sourcePaths={k:p.relative_to(D.parent).as_posix()for k,p in files.items()},
        revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=D,text=True).strip() if (D.parents[2]/'.git').exists() else None)
    save(out/'build.json',rec)
    save(out/'map.json',layout(folder))
if __name__=='__main__':build(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],*map(int,sys.argv[4:]))
