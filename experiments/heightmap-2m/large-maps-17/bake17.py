"""Build the host tools and time each deterministic step with peak working sets."""
from pathlib import Path
import os,json,sys,subprocess,hashlib,time,shutil
import psutil

HERE=Path(__file__).resolve().parent
BAKE=Path(os.environ['H17_BAKE']).resolve()
INPUT=Path(os.environ['H2SRC']).resolve()
MASTER=INPUT/'gen/H2-32768.f32'
ORIGINAL=INPUT/'pages64.bin'
BASE=Path(os.environ['H17_BASE']).resolve()
CONFIG=json.loads((HERE/'bake.json').read_bytes())

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(path,record):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
def run(name,cmd,inputs,outputs):
    print(name,' '.join(str(x) for x in cmd),flush=True)
    stamp=time.perf_counter()
    p=psutil.Popen(list(map(str,cmd)))
    peak=0;peakPrivate=0
    while p.poll() is None:
        try:
            q=p.memory_info()
            peak=max(peak,q.rss,getattr(q,'peak_wset',0))
            peakPrivate=max(peakPrivate,getattr(q,'peak_pagefile',0))
        except psutil.NoSuchProcess:break
        time.sleep(.05)
    if p.wait()!=0:raise RuntimeError(name)
    elapsed=time.perf_counter()-stamp
    def records(fs):return {p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in fs}
    result=dict(name=name,elapsed=elapsed,peakResident=peak,peakPrivate=peakPrivate,
                config=CONFIG,inputs=records(inputs),outputs=records(outputs))
    print(name,round(elapsed,2),'s',peak,'bytes peak',flush=True)
    save(BAKE/(name+'.json'),result)
def compile_tool(name):
    exe=BAKE/(name+'.exe')
    flags=['-std=c++17','-Wl,--no-insert-timestamp','-static','-O3','-mavx2','-ffp-contract=off','-fno-math-errno','-Wall','-Wextra']
    subprocess.run(['g++',*flags,str(HERE/(name+'.cpp')),'-o',str(exe)],check=True)
    return exe
def sun():
    assert CONFIG['stepMetres']==2 and CONFIG['side']==16385 and CONFIG['sunXZ']==[0,1]
    assert CONFIG['azimuths']==16 and CONFIG['occlusionSpacing']==4
    assert sha(MASTER)=='f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30'
    exe=compile_tool('sun17')
    run('sun',[exe,MASTER,BAKE,CONFIG['elevation'],CONFIG['halfWidth'],CONFIG['workers']],
        [MASTER,HERE/'sun17.cpp',HERE/'field17.hpp'],[BAKE/'field.bin',BAKE/'blocker.u16'])

def settlements():
    world=json.loads((BASE/'results/catalogues/anchored.json').read_bytes())
    rows=[]
    for site in world['sites']:
        a,b=site['low'],site['high']
        rows.append((0,a[0],a[2],b[0],b[2],4))
    # Short walks from the houses to the two closest neighbouring sites.
    for group in world['groups']:
        pts=world['sites'][group['first']:group['first']+group['count']]
        for a in pts:
            links=sorted(((b['x']-a['x'])**2+(b['z']-a['z'])**2,b['id'],b) for b in pts if a!=b)
            for d,_,b in links[:2]:
                if d<=36**2:rows.append((1,a['x'],a['z'],b['x'],b['z'],1.55))
        x,_,z,r,_,s=group['box']
        for axis,at,lo,hi in world['lanes']:
            if axis==2 and lo<x<hi and abs(z-at)<s+6:
                rows.append((1,x-r-5,at,x+r+5,at,2.25))
            if axis==0 and lo<z<hi and abs(x-at)<r+6:
                rows.append((1,at,z-s-5,at,z+s+5,2.25))
    file=BAKE/'wear.txt'
    file.write_text(''.join(' '.join(map(str,row))+'\n' for row in rows),encoding='ascii',newline='\n')
    return file
def material(mode):
    p=settlements()
    exe=compile_tool('land17')
    inputs=[MASTER,HERE/'land17.cpp',BAKE/'field.bin',p]
    if mode!='author':inputs.append(BAKE/'albedo.bin')
    outputs=[BAKE/'albedo.bin',BAKE/'full.rgb'] if mode=='author' else [BAKE/(mode+'.rgb')]
    run('paint-'+mode,[exe,MASTER,BAKE,p,CONFIG['seed'],CONFIG['skyStrength'],CONFIG['workers'],mode],inputs,outputs)

def pack(mode):
    dst=BAKE/mode
    dst.mkdir(exist_ok=True)
    assert sha(ORIGINAL)=='71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23'
    exe=compile_tool('index17')
    run('pack-'+mode,[exe,ORIGINAL,BAKE,mode,dst,CONFIG['workers']],
        [BAKE/(mode+'.rgb'),BAKE/'albedo.bin',ORIGINAL,HERE/'index17.cpp'],
        [dst/n for n in ('pages64.bin','base.bin','palette.bin','index.bin')])
def main(steps):
    BAKE.mkdir(parents=True,exist_ok=True)
    for step in steps:
        if step=='sun':sun()
        elif step in ('author','local','sunlit','albedo','full'):material('sun' if step=='sunlit' else step)
        elif step.startswith('pack-'):pack(step.split('-')[1])
        else:raise ValueError(step)
if __name__=='__main__':main(sys.argv[1:])
