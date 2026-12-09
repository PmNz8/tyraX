from pathlib import Path
import subprocess,sys,hashlib
D=Path(__file__).resolve().parent
def sources():
    files='surface.hpp picker.hpp bridge.cpp topology.cpp budget.hpp build4.py runtime4.py'.split()
    return hashlib.sha256(b''.join((D/f).read_bytes() for f in files)).hexdigest()
def build(work):
    folder=work/'c1';folder.mkdir(exist_ok=True,parents=True)
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-ffp-contract=off','-static','-shared',
                    'topology.cpp','-o',str(folder/'engine.dll')],cwd=D,check=True)
    (folder/'source.txt').write_text(sources())
    old=D.parent/'large-maps-3'
    aux=work/'release'/'n1';aux.mkdir(parents=True,exist_ok=True)
    (aux/'release.cpp').write_text('#include "bridge.cpp"\nAPI void ceiling(I value){limit=value;}\n')
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-ffp-contract=off','-static','-shared',
                    '-I'+str(old), 'release.cpp','-o','engine.dll'],cwd=aux,check=True)
if __name__=='__main__':build(Path(sys.argv[1]).resolve())
