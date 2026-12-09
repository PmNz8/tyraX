"""Build and run isolated overlays of the frozen H2 experiment."""
import json,shutil,sys,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE))
from build import replace,between,write,sha
from run import MAIN
def overlay(dst,variant):
    for f in (BASE/'runtime').iterdir():
        if f.is_file():write(dst/f.name,f.read_text())
    if variant=='base':return
    file=dst/'height_selection.hpp'
    s=file.read_text()
    s=between(s,'inline bool separated(', 'inline std::uint8_t coarseCornerMask(', '')
    s=between(s,'inline bool balance(', 'template <typename Provider>\nvoid buildInto', (HERE/'grid.hpp').read_text()+'\n')
    write(file,s)

def scripts(w,variant):
    root=w/'stage2'/variant
    dst=root/'runtime'
    overlay(dst,variant.split('-')[0])
    build=(BASE/'build.py').read_text()
    build=replace(build,'HERE=Path(__file__).resolve().parent',f'HERE=Path({str(BASE)!r})')
    build=replace(build,'RT=HERE/"runtime"','RT=Path(__file__).resolve().parent/"runtime"')
    build=between(build,'    fixture=w/','    dest.mkdir','''    fixture=RT.parent/"game"
    m=generate(w,fixture,base)
    dest=RT.parent/"build"
''')
    run=(BASE/'run.py').read_text()
    run=between(run,'    root=w/','    elf=root/', '''    root=Path(__file__).resolve().parent/"build"
''')
    write(root/'build.py',build)
    write(root/'run.py',run)
    return root

def lab(w,variant,cases):
    root=scripts(w,variant)
    def call(script,*args):
        subprocess.run([sys.executable,'-B',root/script,w,*args],check=True)
    if 'build' in cases:
        call('build.py',*(['--object'] if variant.endswith('-object') else []))
        cases.remove('build')
    if not cases:return
    if 'all' in cases:cases=MAIN+['zero-T1','zero-T2','zero-circuit','central','legacy','m0-flight','m0-turn','play','bad']
    if 'screen' in cases:cases=['flight','turn']
    call('run.py','--label','s2-'+variant,*cases)
if __name__=='__main__':lab(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
