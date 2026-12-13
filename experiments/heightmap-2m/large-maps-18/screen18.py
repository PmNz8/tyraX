"""Index the quick optical screens from the exploration tree.

These runs do not set a pass or fail on the final product. Retain the short
startup and image populations and report clocks only for uncaptured steps.
"""
from paths18 import *
import measure18 as read
from score18 import csvfile,quant
import numpy as np
from collections import Counter

def index():
    targets=[];takes=[];excluded=[]
    for b in sorted((WORK/'builds').iterdir()):
        if not (b/'build.json').is_file():continue
        info=doc(b/'build.json');name=b.name
        assert info['elf']==sha(b/'H6.elf')
        record=dict(arm=name,elf=info['elf'],parent=info.get('parent18'),revision=info.get('revision'),
            atlas=info.get('atlas18'),world=info.get('world18'),loaded=doc(b/'map.json')['sizes']['loaded'],
            library=info.get('library18',{}).get('bytes'),mode=info.get('settings18',{}).get('MODE'),
            **info.get('settings18',{}))
        targets.append(record)
        root=RESULTS/name
        for p in sorted((WORK/'runs'/name).glob('*')):
            if p.name=='pcsx2-runtime':continue
            dst=root/p.name
            raw=p/'elf/H6.gs'
            trace=dst/'H6.bin.gz'
            job=dst/'run.json'
            if not job.is_file()or not trace.is_file():
                excluded.append(dict(arm=name,label=p.name,job=job.is_file(),trace=trace.is_file(),
                    gsBytes=raw.stat().st_size if raw.is_file()else 0))
                continue
            c=doc(job)
            assert c['elf']==info['elf']
            route,cap,_,n,w,verify,chase,parts,policy,photo=map(int,c['config'].split())
            m,t,r,l=read.load(dst)
            role='minimal' if not len(r) else 'witness' if verify else 'photos' if photo else 'terrain' if parts==0 else 'time'
            row=dict(arm=name,label=p.name,route=route,role=role,config=c['config'],trace=sha(trace),
                volume=c['disc'],rows=len(r),shots=raw.stat().st_size//802816 if raw.exists()else 0)
            if role in ('time','terrain'):
                mask=np.array([v['i']>=0 and v['k']>=150 and not(v['screen']&1)for v in r])
                row['used']=int(mask.sum())
                row['peakGS']=max(v['bytesGS']for v in r)
                if mask.any():
                    service=np.asarray([v['service'] for v in r])[mask]/read.CYCLES
                    row.update(quant(service))
                    row['late']=int((service>1001./60).sum())
                    if l is not None:
                        d=l[mask]
                        row['overflow']=int(l['overflow'].sum())
                        for key in ('meshV','cardV','bags','herbs','tree1','rock1','ground','near','mid','far',
                                  'project','submit','leafV','stoneV','held','gif'):
                            if key not in d.dtype.names:continue
                            f=d[key].astype(float)
                            if key in ('project','submit'):f/=read.CYCLES
                            row[key+'Mean']=float(f.mean())
                            row[key+'Peak']=float(f.max())
            takes.append(row)
        print(name,len(takes),len(excluded),flush=True)
    folder=RESULTS/'screen18'
    csvfile('programs',targets,folder)
    csvfile('runs',takes,folder)
    csvfile('unscored',excluded,folder)
    counts=Counter(r['role']for r in takes)
    print('Programs',len(targets),'optical',counts,'unscored',excluded[:6],flush=True)

if __name__=='__main__':index()
