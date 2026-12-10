"""Build the experiment on the frozen PS2DEV, using the original compiler checks."""
from base8 import *
import shutil,re
sys.path.insert(0,str(D.parent/'large-maps-5'))
import native
def layout(work):
    # Only h4.o belongs to this guest. The full LOAD also includes all archives.
    lines=(work/'h4.map').read_text(errors='replace').split('Linker script and memory map')[-1].splitlines()
    sections=[]
    for line in lines:
        m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+h4\.o$',line)
        if m and int(m[1],16)>=0x100000 and int(m[2],16):sections.append((line.strip(),int(m[2],16)))
    bss=sum(n for s,n in sections if s.startswith('.bss '))
    assert bss>1000000
    load=[l.split() for l in (work/'layout.txt').read_text().splitlines() if l.strip().startswith('LOAD')]
    total=sum(x[1] for x in sections)
    return dict(sections=sections,sizes=dict(app=total,bss=bss,loaded=sum(int(l[5],16)for l in load),
        file=sum(int(l[4],16)for l in load),base=66564,linked=total-66564-bss))
def build(work,out,name,opt,policy,logger,check=0,frozen=0):
    variant=16179
    dst=out/name;folder=work/name;src=folder/'src'
    assert not dst.exists() and not folder.exists()
    (src/'ee').mkdir(parents=True)
    # Copy headers into one translation unit directory so nested quoted includes
    # resolve against this experiment before the frozen implementation.
    files={p.name:p for root in (OLD,SEVEN,D) for p in root.glob('*.hpp')}
    files.update({'game.cpp':D/'game.cpp','build8.py':D/'build8.py'})
    for key,p in files.items():shutil.copyfile(p,src/key)
    config=f'#define H7_VARIANT {variant}\n#define H7_LOG {logger}\n'
    config+=f'#define H8_OPT {opt}\n#define H8_POLICY {policy}\n#define H8_FREEZE {frozen}\n'
    (src/'config.hpp').write_bytes(config.encode()+(src/'config.hpp').read_bytes())
    shutil.copyfile(src/'game.cpp',src/'h5.cpp')
    shutil.copyfile(OLD/'media/base.f32',src/'ee/replay.bin')
    assert native.sha(src/'ee/replay.bin')=='a8ddff322b2bdc91a3b8dc9af7d2e8adfd6e25092b4388c36fda26975c220855'
    if frozen:
        with (src/'ee/replay.bin').open('ab') as stream:stream.write((D/'results/cuts.bin').read_bytes())
    native.D=src;native.SOURCES=sorted(files)
    dst.mkdir(parents=True)
    if logger==4:
        # Use the same linker invocation with allocation-site probes enabled.
        from types import SimpleNamespace
        wraps=['-Wl,--wrap='+s for s in 'malloc calloc memalign realloc free _Znwj _Znaj _ZdaPv _ZdlPv _ZdlPvj'.split()]
        def link(cmd,**kwargs):
            if cmd[1]=='h4.o':cmd=[*cmd[:2],*wraps,*cmd[2:]]
            return subprocess.run(cmd,**kwargs)
        native.subprocess=SimpleNamespace(run=link,PIPE=subprocess.PIPE,STDOUT=subprocess.STDOUT)
    rec=native.build(folder,12,3,check,dst/'H6.elf')
    if logger==4:
        native.subprocess=subprocess
        rec['link'][:0]=wraps
        import gzip
        (dst/'symbols.gz').write_bytes(gzip.compress((folder/'symbols.txt').read_bytes(),mtime=0))
    rec.update(opt=opt,policy=policy,frozen=frozen,main='game.cpp',variant=variant,logger=logger,preamble=config,
        sourcePaths={k:str(p.relative_to(D.parent).as_posix())for k,p in files.items()},
        commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=D,text=True).strip())
    save(dst/'build.json',rec)
    save(dst/'map.json',layout(folder))
if __name__=='__main__':build(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],*map(int,sys.argv[4:]))
