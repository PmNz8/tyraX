"""Replay the same C1 and corrected D2 inputs on the selected stage 6 host library."""
import sys, subprocess
from pathlib import Path
from functools import lru_cache
D=Path(__file__).resolve().parent
OLD=D.parent/'large-maps-5'
sys.path.insert(0,str(OLD))
import pc5 as p

@lru_cache(maxsize=1)
def source():
    files='pc6.py topology.cpp bridge.cpp config.hpp surface.hpp budget.hpp picker.hpp visibility.hpp numbers.hpp prefix.hpp coverage.hpp timers.hpp plan.json'
    return p.digest(p.FROZEN,'Both',[(n,p.sha(D/n)) for n in files.split()],
                    [p.sha(OLD/f) for f in ('pc5.py','negative5.py')],
                    [p.sha(p.S4/f) for f in ('views.py','minimum.py','safety.py')])
def build(work):
    folder=work/'c1';folder.mkdir(exist_ok=True,parents=True)
    subprocess.run(['g++','-std=c++17','-O3','-DH5_MODE=12','-Wall','-Wextra','-ffp-contract=off','-static','-shared',
                    'topology.cpp','-o',str(folder/'engine.dll')],cwd=D,check=True)
    (folder/'d2.txt').write_text(source())
orig=p.one
def run(src,work,out,rt,kw):
    result=orig(src,work,out,rt,kw)
    path=out/'raw'/(result[0]+'.json.gz')
    data=p.read(path);old=p.read(OLD/'results/pc/raw'/path.name)
    assert old['arm']=='D2' and old['events']==data['events'] and old['causes']==data['causes']
    p.equal(result[0],old['trace'],data['trace'])
    data.update(arm='Both',stage5=old['id'])
    p.dump(path,data)
    return result
p.source=source
p.film=lambda folder,label,pairs:dict(source='observer only',count=len(pairs[0]))
p.one=run
p.build=build
p.WORK.update(('exactFallbacks','visits','cacheHits','excludedLeaves','testedVertices','hashProbes'))
if __name__=='__main__':p.campaign5(*map(Path,sys.argv[1:4]),sys.argv[4:])

