"""Run short references using the exact Stage 2 ELF recovered from PR 7."""
from pathlib import Path
import sys,subprocess
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/'stage2'
sys.path[:0]=[str(OLD),str(BASE)]
from lab import replace,between,write,sha,MAIN
from measure import read,save,decode,setup,metrics,MS,quant,differences,profile,np,paired,boot

def runner(dest,control=False):
    s=(BASE/'run.py').read_text()
    s=replace(s,'from build import',f'sys.path.insert(0,{str(BASE)!r})\nfrom build import')
    s=between(s,'    root=w/','    elf=root/',"""    root=Path(__file__).resolve().parent/"build"
""")
    s=replace(s,'quick=(240,0)','quick=(240,0),pivot=(720,77),cross=(480,31),extra=(480,27)')
    if control:
        s=replace(s,'"qfilm_mailbox","--symbols",elf.with_suffix(".elf.sym")','"0x455fb8"')
    write(dest/'run.py',s)
    return dest/'run.py'

def reference(w):
    root=w/'stage3/control'
    if not root.exists():
        subprocess.run([sys.executable,'-B',OLD/'recovery/verify_backup.py',root],check=True)
    return runner(root,True)
if __name__=='__main__':
    w=Path(sys.argv[1]).resolve()
    exe=reference(w)
    for i in [1,2,3]:
        subprocess.run([sys.executable,'-B',exe,w,'--label','s3-control'+str(i),'flight','turn','pivot'],check=True)
