"""Build and check the Stage 4 optical, RAM and host fixtures with the frozen SDK."""
import argparse,json,os,subprocess,sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
def main(a):
    v=a.arm;w=a.work;src=w/('overlay-'+v)
    def call(script,*args):
        subprocess.run([sys.executable,'-B',str(script),*map(str,args)],check=True)
    host=w/'host'/v;scale=w/'scale'/v
    if a.step=='host':
        call(BASE/'stage3/host.py','--overlay',src,'--index',a.pack/'QINDEX.BIN','--witness',a.stage3/'stability/Q2/witness.json','--cxx',a.cxx,'--out',host)
        call(BASE/'stage4/scale4.py','--overlay',src,'--host',host,'--cxx',a.cxx,'--out',scale)
        call(BASE/'stage3/check_more.py','--host',host,'--overlay',src,'--index',a.pack/'QINDEX.BIN','--scale',scale,'--out',w/'safety'/v,'--cxx',a.cxx)
        call(BASE/'stage4/cache_tests.py','--host',host,'--overlay',src,'--index',a.pack/'QINDEX.BIN','--out',w/'cache-tests'/v,'--cxx',a.cxx)
        call(BASE/'stage4/host_checks.py','--out',w/('audit-'+v),'--host',host,'--overlay',src,'--control',a.control,'--index',a.pack/'QINDEX.BIN','--fixture',BASE/'stage3/host_fixture.cpp','--cxx',a.cxx)
    elif a.step=='film-build':
        dest=w/('film-overlay-'+v)
        call(BASE/'stage2study/film.py','prepare','--overlay',src,'--stage1',a.kit,'--out',dest)
        call(BASE/'quiet/build_fixture.py','--repo',a.repo,'--kit',a.kit,'--library',a.lib,'--src',dest,'--out',w/('build-film-'+v),'--project','s2')
    elif a.step=='ram-build':
        dst=w/('ramkit-'+v)
        call(BASE/'stage4/ram4.py','--overlay',src,'--out',dst,'--variant',v)
        call(dst/'stage2ram/build_cache.py','--kit',a.kit,'--repo',a.repo,'--library',a.lib,'--src',dst/v,'--out',w/('build-ram-'+v))
    elif a.step=='ram-run':
        dst=w/('ramkit-'+v)/'stage2ram';elf=w/('build-ram-'+v)/'bin/t2m.elf';run=w/'ram'/v/'runs';ledger=w/'ram'/v/'ledger'
        call(dst/'run.py','--kit',a.kit,'--repo',a.repo,'--pack',a.pack,'--elf',elf,'--out',run,'--cache',os.environ.get('TYRAX_DVD_RUNTIME') or a.repo/'build-terrain-2m/emulator','--plan',a.stage3/'plans/ram.json')
        call(dst/'ledger.py','--runs',run,'--elf',elf.with_suffix('.elf.sym'),'--out',ledger,'--slots','64')
        call(BASE/'stage3/ram_report.py',run,ledger,elf.with_suffix('.elf.sym'))
    else:
        args=['--build-only'] if a.step=='game-build' else []
        call(BASE/'stage3/game.py','--stage1',a.kit,'--repo',a.repo,'--library',a.lib,'--pack',a.pack,'--overlay',src,'--out',w/'game'/v,*args)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['host','film-build','ram-build','ram-run','game-build','game-run'])
    p.add_argument('--arm',required=True)
    for k in ('repo','kit','pack','stage3','work','cxx','lib','control'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
