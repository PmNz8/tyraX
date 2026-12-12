"""Short material fill retry test. Keep the controller and geometry fixed."""
from pressure17 import WORK,RESULTS,read_json,ready,run17,shadeproof17,COMPARE,WINDOW,save,exposure,equivalent
from cost17 import check_one,at,sc,aggregate
from aligned17 import offsets
import numpy as np
import sys
ARM='cRamp'
VERIFY='cCheck'
WIN='winRetry'
TWIN='winBrief'
OLD='bRamp'

def prepare():
    from build17 import build,metadata
    metadata()
    for arm,parent,window in ((VERIFY,'proofC',0),(ARM,'C16',0),(WIN,'C16',1)):
        if not (WORK/'builds'/arm/'build.json').is_file():
            build(arm,parent,'full','fern','1','3','1','74','0','1','flight','brief+retry',str(window))
        assert read_json(RESULTS/arm/'build.json')['retry17']

def screen():
    jobs=[(VERIFY,'nw-40-w_10_1_3'),(WIN,WINDOW),*((ARM,l) for l in COMPARE)]
    for arm,label in jobs:
        if not ready(arm,label):run17.job('candidate',arm,label)
        if arm==VERIFY:
            a=shadeproof17.inspect(arm,label)
            assert all(not (q['badColors'] or q['badUV'] or q['badSeams']) for q in a['frames'])
            assert len(a['frames'])>300

def cost():
    result={}
    for l in COMPARE:
        check_one(OLD,l);check_one(ARM,l)
        x,y,exact,bounded,meta=offsets(OLD,ARM,l)
        rec=dict(match=meta)
        pressure=x[:,sc('pressure')]>0
        previous=np.r_[False,pressure[:-1]]
        for k,eligible in [('active',bounded),('onset',bounded&pressure&~previous),
                            ('sustained',bounded&pressure&previous),('ordinary',bounded&~pressure)]:
            if not eligible.any():continue
            u,v=x[eligible],y[eligible]
            g=dict(before=aggregate(u),after=aggregate(v))
            rec[k]=g
            print(l,k,len(u),*[round(g[t][s],4) for s in ('mean','packMean','p99','peak') for t in g],flush=True)
        result[l]=rec
    save(RESULTS/'tables/retryCost.json',result)

def pixels():
    a,ha,fa,oa=exposure(TWIN)
    b,hb,fb,ob=exposure(WIN)
    from reentry17 import FIRST,LIMIT
    shift=ob-oa
    frames=[]
    for k in range(max(FIRST,FIRST-shift),min(LIMIT,LIMIT-shift)):
        other=k+shift
        if not all(equivalent(a[j],b[j+shift]) and ha[j]==hb[j+shift] for j in (k-1,k)):continue
        row=dict(k=k,offset=other,pressure=a[k]['pressure'],onset=bool(a[k]['pressure'] and not a[k-1]['pressure']))
        d=abs(fa[k-FIRST].astype('i2')-fb[other-FIRST].astype('i2'))
        row.update(pixels=int(np.count_nonzero(d.any(axis=-1))),maxDelta=int(d.max()))
        frames.append(row)
    result=dict(shift=shift,count=len(frames),changes=sum(q['pixels'] for q in frames),
                onsets=sum(q['onset'] for q in frames),pressure=sum(bool(q['pressure']) for q in frames))
    print(result,flush=True)
    save(RESULTS/'tables/retryImages.json',dict(**result,frames=frames))
    assert len(frames)>=480 and result['onsets']>=4 and not result['changes']

if __name__=='__main__':
    for op in sys.argv[1:] or ['prepare','screen','cost','pixels']:
        dict(prepare=prepare,screen=screen,cost=cost,pixels=pixels)[op]()
