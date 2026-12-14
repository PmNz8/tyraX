"""Compare frame service, presentation, DVD and flight on archived and new routes."""
import argparse, csv, sys
from collections import defaultdict
from campaign20 import MOVES, duration
import numpy as np
from pathlib import Path
KEYS='step panel service interval control fauna draw active drawn birds tris lod0 limit missing mask id kind biome ready tap hit total tired started done invalid bytes blocked reason gs heap roofs leaves rocks quads overflow terrainTris clip pages clock'.split()
FLOATS='px pz py h yaw distance dx dz dy energy move speed'.split()
AUX='vy phase beat roll nose heading course orbit pitch eye fov boom raised ground next error required wing clear rate air flap cruise pan eyeClear camX camZ'.split()
ROW=np.dtype([(k,'<u4') for k in KEYS]+[(k,'<f4') for k in FLOATS]+[(k,'<u4') for k in 'evicted mode pressure hud'.split()]+[(k,'<f4') for k in AUX]+[('command','<i4')]+[(k,'<u4')for k in 'actor choose align queue'.split()])
MS=294912.
G=1001/60
def read(folder):
    a=np.fromfile(folder/'H19.bin',dtype=ROW).view(np.recarray)
    assert len(a) and np.array_equal(a.step,np.arange(len(a)))
    return a

TREE=np.dtype({'names':['trees'],'formats':['<u2'],'offsets':[28],'itemsize':92})
NONE=0xffffffff
def csvfile(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def metrics(label,side,a):
    m=a.service/MS
    v=a.interval/MS
    lost=np.maximum(0,np.rint(v/G)-1)*(a.step>0)
    reads=a.started!=NONE
    def r(x):return round(float(x),4)
    return dict(sample=label,version=side,n=len(a),mean_ms=r(m.mean()),p95_ms=r(np.percentile(m,95)),
        p99_ms=r(np.percentile(m,99)),peak_ms=r(m.max()),late=int((m>G).sum()),lost=int(lost.sum()),
        over10=int((m>10).sum()),reads=int(reads.sum()),bytes=int(a.bytes[reads].sum()),
        installed=int((a.done!=NONE).sum()),evicted=int((a.evicted!=NONE).sum()),
        blocked=int(a.blocked.sum()),invalid=int(a.invalid.sum()),held=int((a.reason!=0).sum()),
        heap_B=int(a.heap.max()),gs_B=int(a.gs.max()),mean_ground_tris=r(a.terrainTris.mean()),
        mean_buildings=r(a.roofs.mean()),flora_overflow=int(a.overflow.sum()),max_animals=int(a.drawn.max()),
        fauna_limit=int(a.limit.sum()),fauna_queries_missing=int(a.missing.sum()),
        fauna_hud_ms=r((a.fauna+a.draw).mean()/MS))

# H6 logging without variable-size cuts on the stick driver (route 29).
DETAIL=np.dtype([('ticks','<u4',55),('state','<f8',17),('io','<u4',34),
                 ('shot','<u4',16),('pose','<f4',12),('world','<f8',4)])

def detail(file,n):
    b=np.fromfile(file,offset=180,dtype=DETAIL).view(np.recarray)
    assert len(b)==n and np.array_equal(b.ticks[:,0],np.arange(n))
    return b

def motion(name,a,d):
    delta=np.diff(d.world[:,:2],axis=0)/d.state[:-1,8,None]
    xz=np.hypot(*delta.T)
    vertical=np.diff(d.world[:,2]+d.state[:,3])/d.state[1:,8]
    nextError=abs(d.state[:,13]-d.state[:,14])
    assert np.isfinite(nextError).all() and np.isfinite(a.error).all()
    gap=(d.ticks[:,32]>0)&(d.ticks[:,34]<d.ticks[:,33])
    assert xz.max()<=40 and a.speed.max()<=40 and (a.eyeClear>.39).all(),name
    p=a.h<=9
    speed=np.hypot(a.speed,a.vy)
    def r(x):return round(float(x),5)
    def low(y):return r(y.min()) if len(y) else ''
    return dict(route=name,n=len(a),modes=' '.join(map(str,np.unique(a.mode))),
        max_xz=r(a.speed.max()),position_xz=r(xz.max()),max_vector=r(speed.max()),
        world_vector=r(np.hypot(xz,vertical).max()),world_drop=r(max(-vertical.min(),0)),
        max_descent=r(-min(a.vy.min(),0)),
        max_ascent=r(a.vy.max()),min_h=r(a.h.min()),max_h=r(a.h.max()),bank=r(abs(a.roll).max()),
        orbit=r(abs(a.orbit).max()),final_orbit=r(a.orbit[-1]),fov=r(a.fov.max()),
        min_eye=r(a.eyeClear.min()),low_clear=low(a.clear[p]),max_contact_error=r(abs(a.error).max()),
        max_next_error=r(nextError.max()),short_prefix=int(gap.sum()),
        held=int((a.reason!=0).sum()),waiting_for_pages=int((a.queue!=0).sum()),
        pressure=int((a.pressure!=0).sum()),control_ms=r(a.control.mean()/MS),
        actor_ms=r(a.actor.mean()/MS),max_hud=int(a.hud.max()),taps=int(a.tap.sum()),
        catches=int((a.hit!=0).sum()),tired=int(a.tired.sum()),min_energy=r(a.energy.min()),
        final_energy=r(a.energy[-1]))

def compare(area,talon,out):
    sys.path.insert(0,str(talon/'src'))
    from campaign19 import plan
    out.mkdir(exist_ok=True,parents=True)
    root=area/'runs/Kestrel'
    sets=defaultdict(list)
    evidence={}
    routes=[]
    peaks=[]
    def add(label,side,a):
        if len(a):sets[label,side].append(a)
    def record(name):
        case=root/name
        config=(case/'H6.cfg').read_text().split()
        assert int(config[-1])==0
        b=read(case)
        trees=np.fromfile(case/'H18.bin',TREE)['trees']
        assert len(trees)==len(b)
        evidence[name]=b
        evidence[name+'-trees']=trees
        return b,trees,(b.step>=int(config[4]))&(b.panel==0)
    def spikes(name,q):
        bad=(q.service>MS*G)|((q.interval>MS*G*1.5)&(q.step!=0))
        for p in q[bad]:
            peaks.append(dict(route=name,step=int(p.step),command=int(p.command),
                service_ms=round(p.service/MS,4),flip_ms=round(p.interval/MS,4),
                align_ms=round(p.align/MS,4),choose_ms=round(p['choose']/MS,4),
                start=int(p.started!=NONE),install=int(p.done!=NONE),
                x=round(float(p.px),2),z=round(float(p.pz),2)))
    with np.load(talon/'pomiary/steps19.npz')as old:
        for name,arm,label in plan():
            a=old[name].view(np.recarray)
            ta=old[name+'-trees-Talon']
            b,tb,vb=record(name)
            va=(a.step>=int((root/name/'H6.cfg').read_text().split()[4]))&(a.panel==0)
            group='terrain' if name.endswith('-ground') else 'full'
            for side,q,tree,v in [('Talon',a,ta,va),('Kestrel',b,tb,vb)]:
                add(name,side,q[v])
                add(group,side,q[v])
                add(group+'-all',side,q)
                if group=='full':
                    add('entry',side,q[~v])
                    heavy=(q.roofs>0)&(tree>=50)&(q.terrainTris>=6400)&v
                    add('heavy',side,q[heavy])
                    if arm=='canopy18':add('canopy',side,q[v])
            spikes(name,b[vb])
            # Both use the same prescribed optical tour, pitch function, arm
            # and projection. Also require identical terrain and object counts.
            n=min(len(a),len(b))
            pair=va[:n]&vb[:n]&(ta[:n]==tb[:n])
            for k in ('step','px','pz','h','yaw','terrainTris','roofs','drawn','leaves','rocks'):
                pair&=a[k][:n]==b[k][:n]
            assert (b.fov==60).all()
            for side,q in [('Talon',a[:n]),('Kestrel',b[:n])]:
                add(group+'-paired',side,q[pair])
                if group=='full':
                    heavy=(q.roofs>0)&(ta[:n]>=50)&(q.terrainTris>=6400)
                    add('heavy-paired',side,q[pair&heavy])
            if 'forward-'+name in old:
                corrected=old['forward-'+name].view(np.recarray)
                add('facing','Talon',corrected[corrected.panel==0])
                add('facing','Kestrel',b[vb])
    for name,(route,opts) in MOVES.items():
        b,trees,v=record(name)
        n=duration(route)
        take=v&(b.command>=0)&(b.command<n)
        q=b[take]
        assert np.array_equal(q.command,np.arange(n)),name
        add(name,'Flights',q)
        add('maneuvers','Flights',q)
        add('maneuvers-all','Flights',b)
        add('high-speed','Flights',q[q.speed>=35])
        add('fast-descent','Flights',q[q.vy<=-20])
        add('new-heavy','Flights',q[(trees[take]>=50)&(q.roofs>0)&(q.terrainTris>=6400)])
        d=detail(root/name/'H6.bin',len(b))[take]
        routes.append(motion(name,q,d))
        evidence[name+'-xyz']=np.column_stack((d.world[:,0],d.world[:,2]+d.state[:,3],d.world[:,1]))
        spikes(name,q)
    rows=[]
    for (name,side),lst in sets.items():
        row=metrics(name,side,np.concatenate(lst).view(np.recarray))
        rows.append(row)
        if name in ('full','terrain','canopy','heavy','heavy-paired','full-paired','entry','maneuvers',
                    'new-heavy','fast-descent','high-speed','facing') or row['lost'] or row['late']:
            print(*list(row.values())[:12])
    csvfile(out/'comparison.csv',rows)
    csvfile(out/'flight.csv',routes)
    if peaks:csvfile(out/'exceptions.csv',peaks)
    np.savez_compressed(out/'steps20.npz',**evidence)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('area','talon','out'):p.add_argument(arg,type=Path)
    a=p.parse_args()
    compare(a.area.resolve(),a.talon.resolve(),a.out.resolve())
