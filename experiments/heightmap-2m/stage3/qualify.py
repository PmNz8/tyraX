"""Resume the locked final run without overwriting any previous evidence."""
from experiment import run
from compact import *
WIN='box_copy_blend_pack'
ELF='f9ccd8150aac3deb42be894e9b94a969644aac19f4100e9af33bdd097e4db906'
def controls(w):
    run(w,WIN,['m0-flight','m0-turn','trace-flight','trace-turn','trace-lap','m0-trace-flight','m0-trace-turn','cross'])
    run(w,WIN,['--banks','64','pressure-turn'])
    run(w,WIN+'-probe',['pivot','flight','turn'])
    run(w,WIN+'-film',['flight','turn','lap','cross'])
    run(w,WIN+'-film',['--banks','64','pressure-turn'])
    run(w,WIN+'-film',['--logical','96','recovery-cross'])
    run(w,WIN+'-fast',['T2-1','T340-1'])
    run(w,WIN+'-object',['central'])
    for name in ['base',WIN]:
        run(w,name+'-live',['central'])
        run(w,name+'-reveal',['pivot'])
        run(w,name+'-reveal',['--banks','64','release-pivot'])

if __name__=='__main__':
    w=Path(sys.argv[1]).resolve()
    actual=sha(w/'stage3'/WIN/'build/H2.elf')
    if actual!=ELF:print('Different local link identity. Check source hashes against the published manifest.',actual)
    if 'main' in sys.argv:run(w,WIN,['all'])
    if 'controls' in sys.argv:controls(w)
