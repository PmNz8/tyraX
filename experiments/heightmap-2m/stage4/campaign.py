"""One locked light build. Separate observers do not enter the score."""
from trials import make
from s4lab import *
FINAL='links_bounds'
LOCK='da96c281026f549c94bafd49c1fae7626cf50b8b3ce91e3e5de126d79ddbe9f4'
OPTIONS='links bounds keep dwell idle links_bounds links_bounds_idle'.split()

def controls(w):
    cases(w,FINAL,['m0-flight','m0-turn','trace-flight','trace-turn','trace-lap','m0-trace-flight','m0-trace-turn','cross'])
    cases(w,FINAL,['--banks','64','pressure-turn'])
    cases(w,FINAL+'-probe',SHORT)
    cases(w,FINAL+'-film',['flight','turn','lap','cross'])
    cases(w,FINAL+'-film',['--banks','64','pressure-turn'])
    cases(w,FINAL+'-film',['--logical','96','recovery-cross'])
    cases(w,FINAL+'-fast',['T2-1','T340-1'])
    for name in ['object','live']:cases(w,FINAL+'-'+name,['central'])
    cases(w,FINAL+'-reveal',['pivot'])
    cases(w,FINAL+'-reveal',['--banks','64','release-pivot'])

if __name__=='__main__':
    w=Path(sys.argv[1]).resolve()
    actual=sha(build_path(w,FINAL)/'build/H2.elf')
    if actual!=LOCK:print('Different local link identity. Check source hashes against the manifest.',actual)
    if 'build' in sys.argv:
        for mode in ('film','fast','object','live','reveal'):make(w,FINAL+'-'+mode)
    if 'main' in sys.argv:cases(w,FINAL,['all'])
    if 'controls' in sys.argv:controls(w)
