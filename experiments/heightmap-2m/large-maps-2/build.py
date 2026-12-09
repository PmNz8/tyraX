"""Pin the unchanged DDA, extending its contact subdivision and ratio check only."""
import subprocess,sys
from pathlib import Path
base=Path(__file__).resolve().parent.parent/'large-maps-1'
def build(work):
    work.mkdir(parents=True,exist_ok=True)
    s=(base/'oracle.cpp').read_text()
    for a,b in [('k<=8;k++','k<=32;k++'),('t=k*.5*s','t=k*.125*s'),
        ('a*(k/2)','a*(k/8)'),('(k&1)?.5*(double(p[b])+p[b+a])','(k%8)?p[b]+(double(p[b+a])-p[b])*(k%8)*.125'),
        ('k<8&&((other.s>2*s)||(s>2*other.s))','k<32&&((other.s>4*s)||(s>4*other.s))')]:
        assert s.count(a)==1,a
        s=s.replace(a,b)
    (work/'contacts.cpp').write_text(s,newline='\n')
    flags=['g++','-std=c++17','-O3','-Wall','-Wextra','-ffp-contract=off','-static']
    subprocess.run(flags+['-shared',str(work/'contacts.cpp'),'-o',str(work/'oracle.dll')],check=True)
    for lib in ('engine','planner','verify'):
        subprocess.run(flags+['-shared',lib+'.cpp','-o',str(work/(lib+'.dll'))],check=True)
    subprocess.run(flags+['smoke.cpp','-o',str(work/'smoke.exe')],check=True)
    subprocess.run([str((work/'smoke.exe').resolve())],check=True)
if __name__=='__main__':build(Path(sys.argv[1]))
