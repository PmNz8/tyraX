"""Probe the unchanged 64-slot planner on the complete archived EE checkpoint."""
import argparse,shutil,subprocess,os
from pathlib import Path
def main(a):
    inc=a.work/'host-profile';inc.mkdir(exist_ok=True,parents=True)
    for p in a.overlay.glob('*'):
        if p.is_file():shutil.copy2(p,inc/p.name)
    header=inc/'profile.hpp'
    s=header.read_text().replace('#include <cstdint>','#include <cstdint>\n#include <chrono>')
    l=s.index('inline Word clock()');r=s.index('inline void begin(',l)
    s=s[:l]+'inline Word clock(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}\n'+s[r:]
    header.write_text(s)
    shutil.copy2(a.host/'host_store.hpp',inc/'host_store.hpp')
    path=a.fixture.read_text().replace('current={};auto proposal=', 'planner_probe::begin(f==0?0:f==599?3656:f==600?9595:5000);current={};auto proposal=')
    path=path.replace(');current={};auto proposal=',');if(planner_probe::active)planner_probe::active->frame=f;current={};auto proposal=')
    path=path.replace('    if(f==0 || f==100', '    auto observed=planner_probe::active;planner_probe::active=nullptr;\n    if(f==0 || f==100')
    path=path.replace('    auto before=store.cut.revision();','    planner_probe::active=observed;\n    auto before=store.cut.revision();')
    path=path.replace('  return 0;', '''  std::ofstream bytes(std::string(argv[4])+".probe",std::ios::binary);
  bytes.write(reinterpret_cast<const char*>(&planner_probe::trace),sizeof(planner_probe::trace));
  return 0;''')
    (inc/'probe.cpp').write_text(path)
    env=dict(os.environ);env['PATH']=str(a.cxx.parent)+os.pathsep+env['PATH']
    subprocess.run([a.cxx,'-O2','-std=c++20','-DSTAGE3_HOST','-DSTAGE3_SERVICE','-I'+str(inc),inc/'probe.cpp','-o',inc/'probe.exe'],check=True,env=env)
    subprocess.run([inc/'probe.exe',a.index,a.host/'checkpoint.txt','0',inc/'restore.csv'],env=env,check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','overlay','host','index','fixture','cxx'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
