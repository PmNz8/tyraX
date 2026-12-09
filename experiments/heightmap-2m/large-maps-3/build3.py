"""Use a fresh output directory, never cache a DLL by filename."""
import subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
def build(work,controls=True):
    if controls:
        subprocess.run([sys.executable,'-B','build.py',str(work/'control')],cwd=here.parent/'large-maps-2',check=True)
    (work/'n1').mkdir(exist_ok=True,parents=True)
    for cpp,target in [('bridge','engine'),('motion','motion')]:
        if (here/(cpp+'.cpp')).exists():
            subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-ffp-contract=off','-static','-shared',
                            cpp+'.cpp','-o',str(work/'n1'/(target+'.dll'))],cwd=here,check=True)
if __name__=='__main__':build(Path(sys.argv[1]).resolve(),'--trial-only' not in sys.argv)
