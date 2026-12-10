"""Run one experiment variant, in sequence, with the frozen private PCSX2 profile."""
from trace7 import *
import campaign6,shutil,re
from guest6 import run
CASES={k:(*v[:5],0) for k,v in base.CASES.items()}
CASES.update(gsRestore=(10,7168,1,460,180,0),turns=(5,7168,1,23700,180,0))
def collect(work,out,name):
    f=work/name;dst=out/name
    if name=='disc':return campaign6.collect(work,out,name)
    dst.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(f/'elf/H7.sum',dst/'H7.sum')
    s=summary(dst)
    if s['logger']==4:shutil.copyfile(f/'elf/H7.alloc',dst/'H7.alloc')
    if s['capacity']:
        campaign6.read=read
        campaign6.collect(work,out,name)
    else:
        for k in ('H6.cfg','H6.done','H6.bin'):shutil.copyfile(f/'elf'/k,dst/k)
        shutil.copyfile(f/'run.json',dst/'run.json')
        lines=(f/'emulog.txt').read_text(errors='replace').splitlines()
        (dst/'guest.txt').write_text('\n'.join(x for x in lines if re.search('PCSX2 v|H6 |PS2 Disc =|ELF Loading:',x))+'\n',newline='\n')
    cfg=dst/'H6.cfg'
    cfg.write_bytes(cfg.read_bytes().replace(b'\r\n',b'\n'))
    quick(dst)
    m,t,_=read(dst)
    save(dst/'summary.json',dict(meta=m,tail=t,record=s))
def execute(work,image,arm,keys):
    proof=json.loads(image.with_suffix('.json').read_bytes())
    assert base.sha(image)==proof['sha256']
    build=D/'builds'/arm;elf=build/'H6.elf';info=json.loads((build/'build.json').read_bytes())
    assert info['elf']==base.sha(elf)
    dest=R/arm;work=work/arm
    for name in keys:
        case=name.split('-')[0]
        if (dest/name/'summary.json').exists():
            assert json.loads((dest/name/'run.json').read_bytes())['elf']==info['elf']
            quick(dest/name);continue
        if name=='disc':
            assert proof['files']['TYRAX.ELF']['sha256']==info['elf']
            config='disc'
        else:
            args=list(CASES[case])
            if info['validation']:args[-1]=19 if case not in ('pressure','fault') else 17
            config=' '.join(map(str,args))
        if not (work/name/'elf/H6.done').exists():run(elf,work/name,image,config,timeout=650 if case in ('long','turns') else 150)
        assert json.loads((work/name/'run.json').read_bytes())['elf']==info['elf']
        collect(work,dest,name)
if __name__=='__main__':execute(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],sys.argv[4:])
