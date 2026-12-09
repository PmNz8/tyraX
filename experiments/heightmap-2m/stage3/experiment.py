"""Generate independent H2 overlays. All outputs live in the external Stage 3 tree."""
from compact import *
import lab,shutil

def make(w,name):
    variant,_,mode=name.partition('-')
    template=lab.scripts(w/'stage3/templates','compact'+('-'+mode if mode in ('film','fast') else '-film' if mode=='reveal' else ''))
    root=w/'stage3'/name
    dst=root/'runtime'
    shutil.copytree(template/'runtime',dst,dirs_exist_ok=True)
    b=(template/'build.py').read_text()
    script=runner(root)
    if mode in ('film','fast','reveal'):
        write(script,replace(script.read_text(),'film=name in ("legacy","central")','film=True'))
    if mode=='reveal':
        cap=dst/'capture.hpp'
        write(cap,between(cap.read_text(),'inline unsigned speed;', 'inline void culled', (HERE/'reveal.hpp').read_text()+'\n'))
        cpp=dst/'height_flight.cpp'
        write(cpp,replace(cpp.read_text(),'  ++s.frame;s.draws.clear();',
            '  if(s.frame==603 && s.config.expandedBufferSlots==64)s.config.expandedBufferSlots=320;\n  ++s.frame;s.draws.clear();'))
    if mode=='live':
        b=replace(b,'prop.immutableStreams=true;', (HERE/'dynamic.inc').read_text())
        b=replace(b,'        write(p,replace(p.read_text(),"    s6::markStack();",',
                  '''        write(p,replace('#include "renderer/core/paths/path1/vif1_queue.hpp"\\n'+p.read_text(),"    s6::markStack();",''')
    if variant!='base':
        from variants import modify
        b=modify(variant,dst,b)
    write(root/'build.py',b)
    return root

def run(w,name,cases):
    root=make(w,name)
    def call(script,*args):subprocess.run([sys.executable,'-B',root/script,w,*args],check=True)
    if 'build' in cases:
        args=['--probe'] if name.endswith('-probe') else ['--object'] if name.endswith(('-object','-live')) else []
        call('build.py',*args)
        cases.remove('build')
    if not cases:return
    if cases==['screen']:cases=['flight','turn','pivot']
    if cases==['all']:cases=MAIN+['zero-'+k for k in ('T1','T2','T320','T340','circuit')]+['central','legacy','play','bad']
    call('run.py','--label','s3-'+name,*cases)

if __name__=='__main__':run(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
