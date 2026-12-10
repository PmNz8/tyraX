"""Verify the frozen DVD and its builds before launching short controls."""
import sys,json,hashlib,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent
OLD=D.parent/'large-maps-6'
sys.path.insert(0,str(OLD))
import deferred6 as base, rebuild6
PIN='83d8509ab017ae2c58ab488380b6d3e5b70f4adb'
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')
def verify(src,image):
    db=json.loads((OLD/'results/SOURCES.json').read_bytes())
    files=[(src/'gen/H2-32768.f32',1073872900,'f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30'),
           (src/'pages64.bin',1481896960,'71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23'),
           (image,1485125632,'be359571e98cf44d0cbb83ab0602ab6077aef126306ca9856f9de9572a211708')]
    for f,n,h in files:assert f.stat().st_size==n and base.sha(f)==h,f
    assert json.loads(image.with_suffix('.json').read_bytes())==db['disc']
    for name,r in db['builds'].items():
        folder=OLD/name
        assert base.sha(folder/'build.json')==r['receipt'] and base.sha(OLD/r['input'])==r['inputHash']
        if r['included']:assert base.sha(folder/('H6.elf' if name.startswith('game/') else 'H5.elf'))==r['elf']
        for k,h in r['source'].items():assert hashlib.sha256(rebuild6.source(k,h)).hexdigest()==h
    info=dict(pin=PIN,source=base.sha(OLD/'results/SOURCES.json'),builds=len(db['builds']),
              media={p.name:[n,h] for p,n,h in files},integration=db['integrationCommit'],
              tools={k:db['builds'][k]['elf'] for k in db['builds'] if k.startswith('game/')})
    print(info,flush=True)
    return info
def main(src,image,work,out):
    info=verify(src,image)
    if not (out/'disc/run.json').exists():base.launch(work,out,image,'disc')
    for key in ['flight-1','traverse-1']:
        base.one(work,out,image,key)
        meta,tail,rows=base.read(out/key)
        old=json.loads((OLD/'results/deferred'/key/'run.json').read_bytes())
        now=json.loads((out/key/'run.json').read_bytes())
        for k in old.keys()-{'wallSeconds'}:assert old[k]==now[k],k
        g=rows[meta['prepare']:]
        t=base.np.array([r['service'] for r in g])/base.MS
        info[key]=dict(mean=t.mean(),p95=base.np.percentile(t,95),over=int((t>10).sum()),peak=t.max(),
            grids362=g[362]['new'],bake362=g[362]['bake']/base.MS,seconds=now['wallSeconds'])
        print(key,info[key],flush=True)
    save(out/'preflight.json',info)
if __name__=='__main__':main(*[Path(x).resolve() for x in sys.argv[1:]])
