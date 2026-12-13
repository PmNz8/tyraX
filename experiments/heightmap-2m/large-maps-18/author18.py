"""Generate all four optical record families. The self-contained master stays untouched."""
from paths18 import *

def paths(folder):
    spec=doc(BASE/'results/catalogues/anchored.json')
    lines=(BAKE/'wear.txt').read_text('ascii').splitlines()
    assert sum(t.startswith('0 ') for t in lines)==len(spec['sites'])==236
    for axis,at,lo,hi in spec['lanes']:
        a,b=((lo,at),(hi,at)) if axis==2 else ((at,lo),(at,hi))
        lines.append(' '.join(map(str,(1,*a,*b,3.8))))
    return write(folder/'clear.txt','\n'.join(lines)+'\n')

def author(folder):
    if (folder/'pages64.bin').exists():raise FileExistsError(folder)
    exe=host_tool('world18',folder)
    inputs=(MASTER,BAKE/'field.bin',BAKE/'albedo.bin',paths(folder),BAKE/'full/pages64.bin')
    clock=measure([exe,*inputs,folder,BAKE/'full/palette.bin'])
    print(clock,flush=True)
    pack=dict(tool=entry(exe),source={n:entry(HERE/n) for n in ('seed18.hpp','world18.cpp','shade18.inc')},
              outputs={n:entry(folder/n) for n in ('sites.bin','pages64.bin','clear.txt')})
    save(folder/'author18.json',pack)
    save(folder/'host18.json',clock)
    print(pack['outputs'])
if __name__=='__main__':author(DATA/(sys.argv[1] if len(sys.argv)>1 else 'world'))
