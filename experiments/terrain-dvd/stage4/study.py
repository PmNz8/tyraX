"""Reproduce the optical, temporal and seven-camera checks for one arm."""
import argparse,csv,gzip,hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
BASE=Path(__file__).resolve().parents[1]
def call(script,*args):
    subprocess.run([sys.executable,'-B',str(BASE/script),*map(str,args)],check=True)
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2))
def rich(a):
    runs=a.work/'runs'/a.arm
    for tag in ('stop-resume','rich-legacy','rich-central','rich-pace20','rich-pace40'):
        r=runs/tag
        call('stage2runtime/audit_stream.py',r,BASE/'regular/regular_patterns.hpp')
        if tag=='stop-resume':call('stage3/decode.py',r,a.out/'stability'/a.arm,a.pack/'QINDEX.BIN')
    for speed in (20,40):
        run=runs/('rich-pace'+str(speed));dest=a.out/'deadlines'/a.arm/str(speed)
        call('stage3/deadlines3.py',run,a.stage3/'deadlines'/f'targets-{speed}.csv.gz',dest)
        with gzip.open(dest/'episodes.csv.gz','rt') as f:episodes=list(csv.DictReader(f))
        with gzip.open(run/'guest/frames.csv.gz','rt') as f:frames=list(csv.DictReader(f))
        times=np.cumsum([int(r['clock_period'])/294912 for r in frames]);n=len(frames)
        oldest=np.zeros(n,dtype=int);counts=oldest.copy()
        for e in episodes:
            b=int(e['birth']);end=int(e['first']) if e['first'] else int(e['end'])
            oldest[b:end]=np.maximum(oldest[b:end],np.arange(end-b));counts[b:end]+=1
        spans=[times[b+30]-times[b] for e in episodes if e['held30']=='True' and (b:=int(e['birth']))+30<n]
        with gzip.open(dest/'outstanding.csv.gz','wt',newline='') as f:
            w=csv.writer(f);w.writerow(['frame','outstandingSpatialNeeds','oldestFrames','oldestMs','transactionQueue'])
            w.writerows((i,int(counts[i]),int(oldest[i]),times[i]-times[i-oldest[i]],frames[i]['q_queue']) for i in range(n))
        save(dest/'elapsed.json',dict(windowMs=dict(zip(('min','median','p95','max'),map(float,np.percentile(spans,[0,50,95,100])))),
           oldestFrames=int(oldest.max()),oldestMs=float(max(times[i]-times[i-oldest[i]] for i in range(n))),
           maxPending=int(counts.max()),maxTransactionVariants=max(int(r['q_queue']) for r in frames)))
    for route,number in [('legacy',1),('central',0)]:
        run=runs/('rich-'+route)
        call('regular/guest_depth.py',a.kit,a.helpers,a.helpers/'embedded-A.f32',a.pack,run/'guest',a.out/'quality'/a.arm/'rich-cuts'/route,'--route',number,'--representation','strip')
    call('stage3/quality.py','--kit',a.kit,'--helpers',a.helpers,'--pack',a.pack,'--depth',a.out/'quality'/a.arm/'rich-cuts','--out',a.out/'quality'/a.arm/'rich')
def film(a):
    import re
    q=a.out/'quality'/a.arm;shots=q/'GS-captures';d=q/'GS-cuts'
    table=(BASE/'regular/regular_patterns.hpp').read_text();tris={int(m):int(t) for m,t in re.findall(r'\{strip16_(\d+), \d+, (\d+), \d+\}',table)}
    assert len(tris)==16
    for route in ('central','legacy'):
        r=a.work/'film'/a.arm/('strip-GS-'+route)
        call('stage2study/film.py','decode','--case',r,'--out',shots)
        refs={s['frame']:s['reference'] for s in json.loads((q/'rich-cuts'/route/'guest-depth.json').read_text())['samples']}
        frames=json.loads((shots/('strip-GS-'+route+'.json')).read_text())
        proof=json.loads((r/'guest/run.json').read_text())
        save(d/route/'guest-depth.json',dict(elf=proof['embedded_elf']['sha256'],iso=proof['image_sha256'],
          sourceTrace=hashlib.file_digest((r/'guest/payload.bin').open('rb'),'sha256').hexdigest(),
          samples=[dict(frame=s['frame'],pose=s['pose'],cut=s['cut'],drawn=s['draw'],records=s['records'],
            rgbSHA256=s['rgbSHA256'],triangles=sum(tris[m] for m in s['draw'].values()),reference=refs[s['frame']]) for s in frames]))
    call('stage3/quality.py','--kit',a.kit,'--helpers',a.helpers,'--pack',a.pack,'--depth',d,'--out',q/'GS')
    import inspect
    sys.path[:0]=[str(BASE/'regular'),str(BASE/'stage2study')]
    from scene_horizon import main
    body=inspect.getsource(main).split("    doc=['# Visible ground")[0]
    scope=dict(main.__globals__);exec(compile(body,'seven captured views','exec'),scope)
    scope['main'](argparse.Namespace(bundle=a.kit,helpers=a.helpers,pack=a.pack,actual=q/'unused',flight=shots,output=q/'GS'))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['rich','film']);p.add_argument('--arm',required=True)
    for k in ('kit','stage3','work','out','helpers','pack'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();(rich if a.action=='rich' else film)(a)
