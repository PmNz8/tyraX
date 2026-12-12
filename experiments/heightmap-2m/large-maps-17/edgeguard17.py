"""Audit pre-emption of the first loss of a refinement using recorded states."""
import sys
import numpy as np
from collections import Counter
from stability17 import q,baseline,RESULTS,read,save,selected,trace,locate,project,colour,describe,Y
from settling17 import Recovery
from lab16 import WORK

PROFILES={
    'current':(0,0),'slow':(1,4),'later':(1,14),
    'admit':(1,12,8),'light':(1,4,-1,5,1),'early':(1,4,-1,8,2),
    'wide':(1,4,-1,16,2),'both':(1,8,8,8,2),'brief':(1,4,0,6,2)
}

def geometry(sim,u,v,a,b):
    x,z,y,dist=trace(sim,u,a)
    if not len(x):return None
    i,d,h,c,w=locate(u,x,z)
    assert np.max(abs(y[i]-h),initial=0)<.00025
    j,e,g,r,s=locate(v,x[i],z[i])
    if not len(j):return None
    xx,zz=x[i[j]],z[i[j]]
    col,row,depth=project(b,xx,zz,g)
    view=(abs(col)<=224)&(abs(row)<=224)&(depth>.1)&(np.hypot(xx-b['x'],zz-b['z'])<=4096)
    if not view.any():return None
    src=j[view]
    return (c[src],w[src]),(r[view],s[view]),dist[i[src]],d[src],e[view]

def test(label):
    meta,_,rows=read(RESULTS/'C17'/label)
    sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
    clocks={n:Recovery(*args) for n,args in PROFILES.items()}
    counters={n:Counter() for n in clocks}
    stats={n:[] for n in clocks}
    peaks={n:[] for n in clocks}
    last=None
    for r in rows:
        k=r['k']
        if r['pressure']:q.rebuild(sim,r,None)
        mask=selected(sim.draw if r['pressure'] else None,r)
        states={}
        for name,clock in clocks.items():
            a=clock.step(r,mask)
            states[name]=a
            diff=a['active'][:,1]!=r['active'][:,1]
            counters[name].update(steps=1,active=r['n'],changedSlots=int(diff.sum()),changedSteps=int(diff.any()),
                                   changedNoPressure=int(diff.any() and not r['pressure']))
        near=r['pressure'] or any(e.debt for e in clocks.values()) or (k<len(rows)-1 and rows[k+1]['pressure'])
        if k<meta['prepare'] or r['screen']&1:
            last=None
            continue
        if not near and last is None:continue
        if not r['pressure']:q.rebuild(sim,r,None)
        tiles=sim.draw.copy()
        if last is not None:
            prior,u,cut=last
            g=geometry(sim,u,tiles,prior['current'],r)
            if g:
                p,t,dist,d,e=g
                cache={}
                def lookup(rec,mesh,m,probe,i):
                    key=(i,rec['active'].tobytes())
                    if key not in cache:cache[key]=colour((rec,mesh,m),*probe)[0]@Y
                    return cache[key]
                for name in clocks:
                    before=lookup(prior[name],u,cut,p,0)
                    after=lookup(states[name],tiles,mask,t,1)
                    if name=='current':ref=after
                    delta=np.abs(after-before)
                    bias=np.abs(after-ref)
                    stats[name].append(np.column_stack((delta,dist,bias,e-d)))
                    top=int(delta.argmax())
                    peaks[name].append([float(delta[top]),int(k),int(d[top]),int(e[top]),float(dist[top])])
        last=(states,tiles,mask) if near else None
        if k%250==0:print(label,k,flush=True)
    data={}
    for name in clocks:
        change,distance,bias,shift=np.concatenate(stats[name]).T
        near=distance<80
        mid=(distance>=80)&(distance<400)
        hits=shift>0
        data[name]=dict(args=PROFILES[name],counts=dict(counters[name]),changes=describe(change),
            firstLoss=describe(change[hits]),near=describe(change[near]),middle=describe(change[mid]),bias=describe(bias),
            biasNear=describe(bias[near]),biasMiddle=describe(bias[mid]),peak=sorted(peaks[name],reverse=True)[:12])
        item=data[name]
        print(label,name,*(item[p]['over8'] for p in ('changes','near','middle','firstLoss')),
              round(item['changes']['peak'],2),round(item['bias']['mean'],4),item['bias']['over8'],
              item['counts']['changedSlots'],flush=True)
    save(WORK.parent/'NW17/results/tables'/('frontier-'+label+'.json'),data)

if __name__=='__main__':
    for l in sys.argv[1:] or ('nw-40-q1','nw-20-q1','pressure'):test(l+'_10_1_3')
