"""Matched GS readbacks. Pixel contribution after occlusion is an upper bound on recognition."""
from measure18 import *
import csv
RINGS=[600,1000,1500,1850,2400,3000,4097]
def capture(arm,label):
    f=WORK/'runs'/arm/label/'elf/H6.gs'
    return np.memmap(f,dtype='u1',mode='r').reshape(-1,448,448,4)

def compare(full,bands,label):
    assert label.endswith('_1004')
    up,down=(capture(a,label) for a in (full,bands))
    r,l=load(RESULTS/full/label)[2:]
    rr,ll=load(RESULTS/bands/label)[2:]
    assert len(up)==len(down)==57
    diffs=[]
    for i in range(-1,19):
        k=152+4*i
        v,b=r[k],rr[k]
        mismatches=[name for name in 'x z eye pitch yaw px pz actorY pose tri count active plan decor signature'.split() if not np.array_equal(v[name],b[name])]
        if mismatches or v['screen']&1 or b['screen']&1:raise ValueError((label,k,mismatches))
        delta=np.abs(up[k//4,:,:,:3].astype('i2')-down[k//4,:,:,:3]).max(2)
        what=('forest','stone','peak')[i//6] if 0<=i<18 else ('housing' if i==18 else 'identical')
        if i==-1:assert delta.max()==0,(label,int(delta.max()),np.sum(delta>0))
        n=i%6
        threshold=delta>=8
        item=dict(test=label.split('-')[0],k=k,layer=what,lo=RINGS[n] if 0<=i<18 else '',
            hi=RINGS[n+1] if 0<=i<18 else '',anyPx=int((delta!=0).sum()),eight=int(threshold.sum()),
            strong=int((delta>=24).sum()),maxDelta=int(delta.max()),columns=int(threshold.any(0).sum()),
            rows=int(threshold.any(1).sum()),trees=int(l[k]['tree']),rocks=int(l[k]['rock']),
            peaks=int(l[k]['peaks']),houses=v['submitted'],houseFar=round(v['farthest'],2),
            farTree=round(float(np.sqrt(l[k]['farTree'])),1),farRock=round(float(np.sqrt(l[k]['farRock'])),1),
            farPeak=round(float(np.sqrt(l[k]['farPeak'])),1),
            overflow=int(l[k]['overflow'])+int(ll[k]['overflow']))
        diffs.append(item)
    return diffs

def main(full,bands,*labels):
    rows=[]
    for label in labels:
        d=compare(full,bands,label)
        rows+=d
        print(d[-1]['test'],' '.join(str(v['eight'])for v in d[1:]),d[-1]['houseFar'],
              'ov',sum(p['overflow']for p in d))
    with (RESULTS/(full+'-'+bands+'.csv')).open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)

if __name__=='__main__':main(*sys.argv[1:])
