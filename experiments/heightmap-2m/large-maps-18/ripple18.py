"""Short motion A/B. The same side crops avoid animation. This is not a motion-compensated error."""
from paths18 import *
import numpy as np
def check(arm,label):
    p=WORK/'runs'/arm/label/'elf/H6.gs'
    step=int(label.split('_')[-1])-1000
    assert step in (1,2)
    raw=np.memmap(p,mode='r',dtype='u1').reshape(-1,448,448,4)[150//step:,:,:,:3]
    assert len(raw)>100
    rows=[(201,267),(267,322),(322,380)] if label.startswith('surge-')else [(0,148),(148,340),(340,448)]
    print(arm,label)
    samples=[]
    for y0,y1 in rows:
        def sides():
            for section in [slice(5,89),slice(-89,-5)]:
                region=raw[:,y0:y1,section].astype('f')
                y=region[:,:, :,0]*.299+region[:,:,:,1]*.587+region[:,:,:,2]*.114
                yield y
        y=np.concatenate(list(sides()),axis=2)
        change=np.abs(np.diff(y,axis=0))
        acceleration=np.abs(np.diff(y,2,axis=0))
        record=dict(rows=[y0,y1],frames=len(y),step=step,mean=float(y.mean()),std=float(y.std()),
                    adjacent=float(change.mean()),second=float(acceleration.mean()),
                    above8=float((acceleration>8).mean()),above20=float((acceleration>20).mean()))
        print(y0,*[round(v,5) for v in list(record.values())[3:]])
        samples.append(record)
    save(RESULTS/'ripple18'/arm/(label+'.json'),samples)
if __name__=='__main__':
    for a in sys.argv[1:]:
        for label in ('surge-n415_10_1_3_1001','crowns-n432_10_1_3_1002'):check(a,label)
