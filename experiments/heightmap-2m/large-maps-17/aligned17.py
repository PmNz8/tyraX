"""Supplementary route alignment. Never replaces the unfiltered cost table."""
from collections import defaultdict
import sys
import numpy as np
from cost17 import PARENT,TIMED,MAIN,OUT,plan,route,at,sc,read,read_json,RESULTS,series,save,aggregate,check_one,ready

# The motion script for some legacy cases starts one or two steps sooner
# when the initial DVD panel finishes sooner. The offset uses the first
# accepted move (or first shown step on a stationary route), never timing.
def origin(x):
    for signal in ((x[:,1]==2)&(x[:,sc('moved')]>0),x[:,1]==2):
        hit=np.flatnonzero(signal)
        if len(hit):return int(hit[0])

def offsets(a,b,l):
    x,i=at(a,l);y,j=at(b,l)
    oa,ob=origin(x),origin(y)
    if oa is None or ob is None:return
    count=min(len(x)-oa,len(y)-ob)
    J=np.arange(count)
    A=J+oa;B=J+ob
    on=(x[A,2]>0)&(y[B,2]>0)
    zero=np.void(bytes(16))
    evidence=(i[A,2]!=zero)&(j[B,2]!=zero)
    eq=i[A]==j[B]
    cut=on&evidence&eq[:,2]&eq[:,3]&eq[:,4]
    exact=cut&eq[:,0]&eq[:,1]
    relaxed=exact.copy()
    errors=np.zeros((len(J),3))
    if (cut&~exact).any():
        # Insist on identical phase tags, triangle counts, capped inputs,
        # LOD sets, sampled pose, animation clip and camera to 1 mm.
        ar,br=(read(RESULTS/q/l)[2] for q in (a,b))
        for t in np.flatnonzero(cut&~exact):
            u,v=ar[A[t]],br[B[t]]
            if any(u[k]!=v[k] for k in ('clip','sample','actors','legs')):continue
            def mx(keys):return max(abs(u[k]-v[k]) for k in keys)
            d=mx(('x','z','eye','h','px','pz','actorY'))
            angle=mx(('yaw','pitch','heading'))
            phase=abs(u['phase']-v['phase'])
            errors[t]=d,angle,phase
            relaxed[t]=d<=.001 and angle<=.001 and phase<=.001
    return (x[A],y[B],exact,relaxed,dict(firstA=oa,firstB=ob,deltaSteps=oa-ob,
        eligible=int(on.sum()),sparse=int((on&~evidence).sum()),equalCuts=int(cut.sum()),
        exact=int(exact.sum()),submillimetre=int(relaxed.sum()),
        maximumMetres=float(errors[relaxed,0].max(initial=0)),
        maximumDegrees=float(errors[relaxed,1].max(initial=0)),
        maximumPhase=float(errors[relaxed,2].max(initial=0))))

def run(partial):
    rows=[];data=defaultdict(list)
    for group,a,l in plan(TIMED+('ablate',)):
        if group=='regions':b='light17' if a=='control17' else None
        elif group=='ablate':b='X17' if route(l) in ('walkway','dense','soar') else 'C17'
        else:b=PARENT.get(a)
        if not b:continue
        if not (ready(a,l) and ready(b,l)):
            if partial:continue
            raise FileNotFoundError((a,b,l))
        for arm in (a,b):check_one(arm,l)
        result=offsets(a,b,l)
        if not result:continue
        x,y,exact,near,counts=result
        for kind,mask in [('exact',exact),('bounded',near)]:
            row=dict(group=group,reference=a,arm=b,label=l,match=kind,**counts)
            rows.append(row)
            if not mask.any():continue
            u,v=x[mask],y[mask]
            for key,sel in [('all',np.ones(len(u),bool)),('pressure',u[:,sc('pressure')]>0)]:
                if not sel.any():continue
                for name,r in [('A',u[sel]),('B',v[sel])]:
                    agg=aggregate(r)
                    for k in ('n','mean','p95','p99','peak','over10','late','lost','reads','readBytes','triMean'):
                        row[f'{key}_{k}{name}']=agg[k]
                    if group=='ablate':tag=a
                    elif l.startswith('nw-'):tag=route(l)
                    elif l.startswith('pressure'):tag='forced'
                    elif group in MAIN:tag='mainOther'
                    else:tag=group
                    data[kind,tag,l[-1],key,name].append(r)
    grouped={}
    for (mode,tag,parts,key,name),items in data.items():
        group=f'{mode}-{tag}-{parts}-{key}'
        grouped.setdefault(group,{})[name]=aggregate(np.concatenate(items))
    series(OUT/'aligned17.csv',rows)
    save(OUT/'aligned17.json',grouped)
    for g,p in sorted(grouped.items()):
        if ('nw-' in g or 'forced' in g) and g.endswith('pressure'):
            print(g,p['A']['n'],*[round(p[l][k],4) for k in ('mean','p99') for l in ('A','B')],flush=True)

if __name__=='__main__':run('--partial' in sys.argv)
