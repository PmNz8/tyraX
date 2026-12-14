from pathlib import Path
import numpy as np
import sys
import argparse

p=argparse.ArgumentParser(description="Compare retained Lark traces with the corner fix and the playable look controls")
p.add_argument('project',type=Path)
p.add_argument('area',type=Path)
p.add_argument('out',type=Path)
arg=p.parse_args()
sys.path[:0]=[str(arg.project/f'Etap{n}'/('Wydanie_Kamera' if n==20 else 'Wydanie')/'src') for n in (22,21,20,19)]
import compare20 as co, results22 as m
m.co=co
out=arg.out
out.mkdir(exist_ok=True,parents=True)
routes=['turn','town','wallwood-q1','spokes-q1','low-bend']
def take(side,k):
    folder=arg.area/'runs'/side/k
    if side=='Old' and k in routes[1:]:
        folder=arg.project/'Etap23/runs/Trace'/k
    x,d,v=m.read_trace(folder)
    cut={'wallwood-q1':785,'spokes-q1':799}.get(k)
    if cut:v[np.flatnonzero(v)[cut:]]=False
    assert not (x.invalid|x.blocked|x.limit|x.overflow).any()
    return x[v],d[v]

def row(side,k,x,d):
    stats=co.metrics(k,side,x)
    keys='sample version n mean_ms p95_ms p99_ms peak_ms late lost reads installed evicted blocked invalid held heap_B gs_B'.split()
    return {f:stats[f] for f in keys} | dict(page_ms=round(d.ticks[:,8].mean()/co.MS,6),
        publish_ms=round(d.ticks[:,9].mean()/co.MS,6),
        distance_m=m.r(d.state[:,16].sum()),max_slots=int(max(x.pages)),hits=int(np.count_nonzero(x.hit)))
def together(a):
    return np.concatenate(a).view(np.recarray)
def main():
    timings=[]
    for side in ['Old','Core','Final']:
        xs,ds=[],[]
        for name in routes:
            x,d=take(side,name)
            if side!='Old':
                a,b=take('Old',name)
                for k in ('px','pz','h','hit','speed'):
                    assert np.array_equal(a[k],x[k]),(side,name,k)
                if side=='Core':
                    assert np.array_equal(a.orbit,x.orbit)
                    assert np.array_equal(a.started,x.started)
            assert not x.reason.any()
            timings.append(row(side,name,x,d))
            xs.append(x)
            ds.append(d)
        timings.append(row(side,'all',together(xs),together(ds)))
        print(timings[-1])
    co.csvfile(out/'timing.csv',timings)
    corners=[]
    for arm in ('Old','Core','Final'):
        x,d=take(arm,'session')
        corners.append(row(arm,'session',x,d))
        if arm=='Old':
            assert np.all(x.reason==8) and np.isnan(d.state[:,13]).all()
        else:
            assert x.started[0]==(138<<12|88)
            assert d.state[:,16].sum()>60 and not x.reason[12:].any()
    for arm in ('Old','Final'):
        x,d=take(arm,'approach')
        corners.append(row(arm,'approach',x,d))
        page=(138<<12)|88
        assert x.started[25]==page
        if arm=='Final':
            assert not x.reason.any() and d.state[:,16].sum()>70
            assert x.done[32]==page and not d.io[:,10].any()
        else:
            assert d.io[28,10] and d.io[32,11] and (x.reason[48:]==8).all()
    for path in sorted((arg.area/'runs/Final').glob('cross*')):
        x,d=take('Final',path.name)
        assert not x.reason.any() and d.state[:,16].sum()>54
        corners.append(row('Final',path.name,x,d))
    assert len(corners)==17
    co.csvfile(out/'crossings.csv',corners)
    x,d=take('Final','look')
    a=x.orbit
    assert abs(x.pan).max()<=58.01 and abs(a).max()==135
    assert a[870]==-67.5 and a[926]>a[925] and a[290]==135 and a[1584]==-135
    checks=[]
    for i in [291,871,1010,1585]:
        j=i+55 if i==871 else i+120
        assert np.all(a[i:j]==a[i-1]) and a[j]!=a[i-1]
        checks.append(dict(release=i,held_deg=m.r(a[i-1]),frames=j-i,seconds=m.r(d.state[i:j,8].sum()),
                           next_command=j,next_angle=m.r(a[j]),manual=int(i==871)))
    assert a[-1]==0
    co.csvfile(out/'look.csv',checks)

if __name__=='__main__':main()
