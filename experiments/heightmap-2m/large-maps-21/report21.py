"""Make small, comparable tables from the existing H2 flight, DVD and draw traces."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys
import numpy as np
import routes21 as rt

FLORA=np.dtype([('timers','<u4',7),('plants','<u2',3),('lod','<u2',3),('groups','<u2',3),
                ('herbs','<u2'),('peaks','<u2'),('bags','<u2'),('overflow','<u2'),
                ('clusters','<u2',3),('far','<f4',3),('other','<u4',3),('streams','<u2',4)])
BUILD=np.dtype([('cpu','<u4',2),('seen','<u2',3),('draw','<u2',3),('tri','<u2',3),
                ('cross','<u2',4),('changes','<u2'),('groups','<u2'),('tests','<u2'),
                ('reduced','<u2'),('dropped','<u2'),('moved','<u2'),('vertices','<u2')])
def r(x):
    return round(float(x),4)

def scene(folder,a,d,mask):
    f=np.fromfile(folder/'H18.bin',FLORA).view(np.recarray)[mask]
    h=np.fromfile(folder/'H16.bin',BUILD,count=len(a),offset=32).view(np.recarray)[mask]
    t=d.ticks[mask]
    q=a[mask]
    assert (t[:,31]==q.terrainTris).all() and (h.draw.sum(1)==q.roofs).all()
    assert (h.tri.sum(1)==d.shot[mask,4]).all()
    def avg(x):return r(x.mean())
    def lod(label,x):return {label+str(i):avg(x[:,i]) for i in range(3)}
    return dict(n=len(q),terrain=avg(q.terrainTris),**lod('houses',h.draw),
                house_tris=avg(h.tri.sum(1)),dropped=int(h.dropped.sum()),
                dragon_tris=avg(d.shot[mask,3]),trees=avg(f.plants[:,0]),
                rocks=avg(f.plants[:,1]),small=avg(f.plants[:,2]+f.herbs),
                groups=avg(f.groups.sum(1)),**lod('scenery',f.lod),
                scenery_tris=avg((q.leaves+q.rocks)/3),sprites=avg(q.quads),
                animals=avg(q.drawn),birds=avg(q.birds),animal_tris=avg(q.tris),
                visible_bird_steps=int((q.birds>0).sum()),birds_peak=int(q.birds.max()),
                plan=avg(t[:,28]),published=avg(t[:,29]),prepared=avg(t[:,30]),
                cap_steps=int((q.pressure!=0).sum()),short=int(((t[:,32]>0)&(t[:,34]<t[:,33])).sum()),
                choose_ms=avg(t[:,7]/MS),publish_ms=avg(t[:,9]/MS),grid_ms=avg(t[:,10]/MS),
                pack_ms=avg(t[:,11]/MS),io_ms=avg(t[:,8]/MS),resident=avg(q.pages),
                max_pages=int(q.pages.max()),mean_wanted=avg(d.io[mask,0]),
                queue_steps=int((q.queue>0).sum()),queue_peak=int(q.queue.max()),
                missed_queries=int(q.missing.sum()))

def meshes(folder,arm,key):
    # Actual XYZ submissions. Classify by longest X or Z span including
    # triangles split to meet the finer grid along a tile edge.
    a=read(folder)
    d=detail(folder/'H6.bin',len(a))
    sel=d.ticks[:,46]!=0
    data=np.fromfile(folder/'H6.xyz',dtype='<f4').reshape(-1,3,4)
    ends=np.cumsum(a.terrainTris[sel]).astype(int)
    assert ends[-1]==len(data)
    for p,xyz in zip(a[sel],np.split(data,ends[:-1])):
        if p.panel or p.step not in (112,192):continue
        assert np.isfinite(xyz).all() and (xyz[:,:,3]==1).all()
        w=np.ptp(xyz[:,:,[0,2]],axis=1).max(axis=1)
        bins={f'span_{1<<i}m':int((w==1<<i).sum()) for i in range(1,9)}
        assert sum(bins.values())==p.terrainTris
        yield dict(version=arm,site=key,step=int(p.step),h=r(p.h),pitch=r(p.pitch),yaw=r(p.yaw),
                   fov=r(p.fov),triangles=len(xyz),**bins)

def analyse(root,out):
    out.mkdir(exist_ok=True,parents=True)
    records,scenes,hunts,flights,issues,pictures=[],[],[],[],[],[]
    groups=defaultdict(list)
    baseline={}
    frames={}
    def add(arm,key,part,q):
        if len(q):groups[(arm,key,part)].append(q)
    def collect(arm,name,legs,part):
        key=name.removesuffix('-ground')
        # After the regression only the village at 176 m reached the new
        # predictor. Retain the other observations from the single campaign.
        folder=root/arm/name
        if arm=='Cirrus' and key=='village176' and (root/'Predict'/name/'H6.done').exists():
            folder=root/'Predict'/name
        a=read(folder)
        cfg=list(map(int,(folder/'H6.cfg').read_text().split()))
        assert cfg[7]==part and cfg[5]==cfg[9]==0
        valid=(a.step>=cfg[4]) & (a.panel==0)
        if legs:
            valid &= (a.command>=0)&(a.command<duration(legs))
            assert np.array_equal(a.command[valid],np.arange(duration(legs))),name
        q=a[valid]
        add(arm,key,part,q)
        add(arm,'entry',part,a[(a.panel!=0)|(a.step<cfg[4])])
        add(arm,'all',part,q)
        assert (q.h<=256).all() and not (q.invalid|q.overflow|q.limit).any()
        assert not q.blocked.any()
        assert not q.reason.any() or (key=='speed40-q1' and q.reason[0]==16 and not q.reason[1:].any())
        for p in q[(q.service>G*MS)|((q.interval>=1.5*MS*G)&(q.step>0))]:
            issues.append(dict(version=arm,route=name,step=int(p.step),command=int(p.command),
                               h=r(p.h),ms=r(p.service/MS),interval=r(p.interval/MS),
                               align=r(p.align/MS),start=int(p.started!=NONE),install=int(p.done!=NONE)))
        frames[arm+'-'+name]=q
        if not legs:
            add(arm,'legacy',part,q)
            return
        d=detail(folder/'H6.bin',len(a))
        view=next((k for k in rt.VIEWS if key.startswith(k)),None)
        if part:
            scenes.append(dict(version=arm,sample=key,**scene(folder,a,d,valid)))
        if view:
            height=int(key[len(view):])
            assert (q.h==height).all()
            base=baseline.setdefault((view,part),q)
            for field in ('command','px','pz','yaw','pitch','heading','speed','fov','camX','camZ'):
                assert np.array_equal(q[field],base[field]),(key,field)
            if height==96:
                assert np.array_equal(q.terrainTris,base.terrainTris)
            tag='matched'+str(height)
            add(arm,tag,part,q)
            add(arm,tag+'-steady',part,q[(q.command>=25)&(q.command<72)])
            add(arm,tag+'-pan',part,q[abs(q.pan)>15])
            add(arm,tag+'-install',part,q[q.done!=NONE])
            if part and (arm=='Kestrel' or height==256):
                pictures.extend(meshes(folder.with_name(name+'-frame'),arm,key))
        else:
            add(arm,'controls',part,q)
            if part:
                m=motion(key,q,d[valid])
                cap=q.h>=255.99
                step=np.diff(q.py)
                near=cap[1:]&cap[:-1]
                m['cap_frames']=int(cap.sum())
                m['max_step_at_cap_m']=r(abs(step[near]).max()) if near.any() else ''
                m['max_abs_step_m']=r(abs(step).max())
                flights.append(dict(version=arm,**m))
                for i in np.flatnonzero(q.hit):
                    p=q[i]
                    hunts.append(dict(route=key,command=int(p.command),id=int(p.hit),
                                      species=('hare','boar','gull','raven')[p.kind],
                                      h=r(p.h),dy=r(p.dy),range_m=r(p.distance),
                                      before=r(q.energy[i-1]),after=r(p.energy)))
                if key in rt.BIRDS:
                    assert q.hit[120] and q.total[-1]==1 and not (q.id[121:]==q.hit[120]).any()
                if key=='town':assert list(q.kind[q.hit>0])==[2,0]
                if key=='rest':assert q.tired.any() and not q.tired[-1]
                if key=='empty':assert q.tired[0] and q.hit.any() and not q.tired[-1]
                if key=='miss':assert q.tap.any() and not q.hit.any()
            if key=='pilot':
                j=q.command
                high=int(j[q.h>=255.99][0])
                assert (q.mode==0).any() and q.mode[-1]==2 and q.vy.min()<-33
                for label,start,end in [('climb',60,high),('cruise',1100,1347),
                         ('look',1347,1720),('dive',1720,2300),('land',2300,2560),
                         ('walk-launch',2560,len(q))]:
                    add(arm,'pilot-'+label,part,q[(j>=start)&(j<end)])
            if key in ('pilot','snow256','ridge256','rim256'):
                add(arm,'cap',part,q[q.h>=255.99])
                add(arm,'fast-dive',part,q[q.vy<=-20])
                add(arm,'high-install',part,q[(q.h>96)&(q.done!=NONE)])
                add(arm,'beyond96',part,q[q.h>96])
    for arm in ('Kestrel','Cirrus'):
        for name,legs,opts,part in rt.cases(MOVES,arm=='Kestrel'):
            collect(arm,name,legs,part)
    for name,cfg in rt.HISTORY.items():
        collect('Cirrus',name,None,int(cfg.split()[7]))
    for (arm,label,part),items in groups.items():
        q=np.concatenate(items).view(np.recarray)
        m=metrics(label,arm,q)
        over=m.pop('over10')
        records.append(dict(scene='full' if part else 'terrain',**m,terrain_over10=over if not part else ''))
        if label in ('all','matched96','matched176','matched256','controls','cap','entry'):
            print(arm,label,part,*[m[k]for k in ('n','mean_ms','p95_ms','p99_ms','peak_ms','late','lost')],
                  '' if part else over)
    for name,rows in [('times',records),('scene',scenes),('flight',flights),('mesh',pictures),('hunt',hunts),
                      ('exceptions',issues)]:
        if rows:csvfile(out/(name+'.csv'),rows)
    return frames

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('area','kestrel','out'):p.add_argument(name,type=Path)
    p.add_argument('--samples',action='store_true')
    a=p.parse_args()
    sys.path.insert(0,str(a.kestrel/'src'))
    from campaign20 import duration,MOVES
    from compare20 import read,detail,motion,metrics,csvfile,NONE,G,MS
    samples=analyse(a.area/'runs',a.out)
    if a.samples:np.savez_compressed(a.out/'steps21.npz',**samples)
