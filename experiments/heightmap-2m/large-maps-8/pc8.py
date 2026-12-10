"""Replay all stage 6 host controls on the chosen geometry kernels only."""
from base8 import D,OLD,SEVEN,base,save,Path,sys,subprocess
import json,shutil,os,hashlib
from functools import lru_cache
import pc6
p=pc6.p
def files():
    inputs='config.hpp timers.hpp budget.hpp picker.hpp surface.hpp prefix.hpp visibility.hpp numbers.hpp coverage.hpp topology.cpp bridge.cpp pc8.py'.split()
    return {k:D/k if (D/k).exists() else SEVEN/k if (SEVEN/k).exists() else OLD/k for k in inputs}
@lru_cache(maxsize=1)
def source():
    return p.digest(p.FROZEN,'stage8',int(os.environ['H7_GEOMETRY']),
        [(n,base.sha(f))for n,f in sorted(files().items())],base.sha(OLD/'pc6.py'))
def build(work):
    folder=work/'c1';folder.mkdir(exist_ok=True,parents=True)
    src=work/'pc8-sources';src.mkdir(exist_ok=True)
    for k,f in files().items():shutil.copyfile(f,src/k)
    args=['g++','-std=c++17','-O3','-DH5_MODE=12','-DH8_OPT=11','-DH8_POLICY=0','-DH7_VARIANT='+os.environ['H7_GEOMETRY'],
        '-Wall','-Wextra','-ffp-contract=off','-static','-shared','topology.cpp','-o',str(folder/'engine.dll')]
    subprocess.run(args,cwd=src,check=True)
    (folder/'d2.txt').write_text(source())
    save(D/'results/pc/build.json',dict(compiler=base.sha(Path(shutil.which('g++'))),dll=base.sha(folder/'engine.dll'),
         key=source(),command=args,inputs={k:base.sha(v) for k,v in files().items()},
         commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=D,text=True).strip()))
def one(src,work,out,rt,kw):
    result=pc6.run(src,work,out,rt,kw)
    f=result[0]+'.json.gz';path=out/'raw'/f
    prior=p.read(OLD/'results/pc/raw'/f);now=p.read(path)
    assert prior['events']==now['events'] and prior['causes']==now['causes']
    p.equal(result[0],prior['trace'],now['trace'])
    now.update(arm='H8',stage6=prior['id']);p.dump(path,now)
    return result
def report(out):
    totals=dict(ticks=0,cases=0,events=0,frames144=0,decisions=0,due48=0,due144=0,held=0)
    pairs=[]
    for f in (out/'raw').glob('*.json.gz'):
        x=p.read(f);control=p.read(OLD/'results/pc/raw'/f.name)
        assert x['stage6']==control['id'] and x['events']==control['events']
        p.equal(f.name,control['trace'],x['trace'])
        totals['ticks']+=len(x['trace']['crc']);totals['cases']+=1;totals['events']+=len(x['events'])
    for f in sorted((out/'film').glob('*.json.gz')):
        x=p.read(f);y=p.read(OLD/'results/pc/film'/f.name)
        assert x['frames']==y['frames'] and x['cases']['C1']['ratio']==y['cases']['C1']['ratio']
        totals['frames144']+=len(x['frames'])
        if not f.name.startswith('due-'):continue
        label=f.name[4:-8];path='C1-'+label+'-disc-r4096-w32768.json.gz'
        for ev in p.read(out/'raw'/path)['events']:
            a=ev['at30'];b=x['cases']['C1']['ratio'][x['frames'].index(ev['start']+30)]
            ok=lambda v:v is not None and v>=.95
            held=ok(a) and ev['through'] is not None and ev['through']<=30
            pairs.append([label,ev['start'],ev['label'],a,b,held])
            totals['decisions']+=1;totals['due48']+=ok(a);totals['due144']+=ok(b);totals['held']+=held
    print(totals)
    assert totals==json.loads((OLD/'results/PC.json').read_bytes())
    save(out/'compare.json',dict(totals=totals,identical=pairs))
p.source=source;p.one=one;p.build=build
# Retained interior vertices eliminate stores and reads. Compare actual height
# changes, temporal motion, every decision and every CRC without exclusions.
p.WORK.update('blendVertices edgeWrites oldWrites origin phaseReads residual samples sourceReads surfaceBytes'.split())
if __name__=='__main__':
    os.environ['H7_GEOMETRY']=str(int(sys.argv[3]))
    out=D/'results/pc';out.mkdir(parents=True,exist_ok=True)
    if sys.argv[4]=='report':report(out)
    else:p.campaign5(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),out,sys.argv[4:])
