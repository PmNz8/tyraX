"""Follow fixed physical samples through consecutive post-cap terrain meshes.

Trace from the first camera into its terrain, then re-evaluate the *same* XZ
on the next mesh. This isolates the baked vertex component, before GS detail,
clipping by other objects, dither and haze. Films cover the final image.
"""
import math,sys
from collections import Counter
import numpy as np
from visual17 import q,baseline,RESULTS,read,read_json,save,ready,project
from shadeproof17 import field,reference

from matrix17 import TIMED,plan,medium

# Cover every full-scene timing trace with dense post-cap input, including
# duplicate controls and panel tests. Long optical trips retain sparse cuts.
ROUTES=[(a,l.split('_')[0]) for g,a,l in plan(TIMED)
        if g!='travel' and l.endswith('_3') and medium(a)=='candidate']
N=16
J,I=np.indices((N,N))
U=((2*I+1)/N-1)/math.sqrt(3)
V=(1-(2*J+1)/N)/math.sqrt(3)
Y=np.array([.2126,.7152,.0722])

def selected(tiles,r):
    # Reconstruct the surviving refinement nodes from the terminal footprints.
    # This never infers the cut just from the number of submitted triangles.
    if not r['pressure']:return (1<<r['n'])-1
    nodes=set()
    for x,z,d in tiles[:,:3].astype(int).tolist():
        while d<256:
            nodes.add((d.bit_length()<<24)|(x//(8*d)<<12)|(z//(8*d)))
            d*=2
    mask=sum(1<<j for j,(tag,w) in enumerate(r['active']) if int(tag) in nodes)
    assert mask.bit_count()==len(nodes)==r['kept'],(r['k'],len(nodes),r['kept'])
    return mask

def trace(sim,tiles,r,size=N):
    x,z,y=r['x'],r['z'],r['eye']
    yaw,pitch=map(math.radians,(r['yaw'],r['pitch']))
    pose=(x,z,y,yaw,pitch,4096,0,0,32768)
    out,_=sim.obs.trace(tiles,pose,size)
    t=out[:,:,0]
    hit=t>=.2
    cp,sp,cy,sy=math.cos(pitch),math.sin(pitch),math.cos(yaw),math.sin(yaw)
    if size==N:
        u=U[hit];v=V[hit]
    else:
        j,i=np.nonzero(hit)
        u=((2*i+1)/size-1)/math.sqrt(3)
        v=(1-(2*j+1)/size)/math.sqrt(3)
    dx=cy*(cp+v*sp)-sy*u
    dz=sy*(cp+v*sp)+cy*u
    dy=v*cp-sp
    scale=t[hit]/np.hypot(dx,dz)
    return x+dx*scale,z+dz*scale,y+dy*scale,t[hit]

def locate(tiles,x,z):
    # Half-open cells, anti-diagonal split, four corners per square.
    # Query the footprint directly rather than using the game's page index.
    a=tiles[:,:3].astype('i4')
    tx,tz,step=a.T
    valid=(tx<=x[:,None])&(tx+4*step>x[:,None])&(tz<=z[:,None])&(tz+4*step>z[:,None])
    i,j=np.where(valid)
    assert np.all(np.diff(i)>0)
    d=step[j]
    u=(x[i]-tx[j])/d;v=(z[i]-tz[j])/d
    l=u.astype(int);m=v.astype(int)
    u-=l;v-=m
    high=u+v>1
    corner=tx[j]+l*d;row=tz[j]+m*d
    xx=np.stack((corner+high*d,corner+d,corner),1)
    zz=np.stack((row+high*d,row,row+d),1)
    w=np.stack((abs(1-u-v),np.where(high,1-v,u),np.where(high,1-u,v)),1)
    c=4+l+5*m
    h=np.sum(tiles[j[:,None],np.stack((c+6*high,c+1,c+5),1)]*w,axis=1)
    return i,d,h,xx.astype(np.int64)*65536+zz.astype(np.int64),w

def colour(frame,corners,w):
    r,tiles,cut=frame
    codes,palette,_=field('full')
    pos,take=np.unique(corners.ravel(),return_inverse=True)
    rgb,partial=reference(r,cut,codes,palette,np.column_stack((pos>>16,pos&65535)))
    value=np.sum(w[:,:,None]*rgb[take.reshape(corners.shape)],axis=1)
    return value,partial

def evaluate(sim,before,after,retain=None):
    a,u,_=before
    b,v,_=after
    x,z,y,dist=trace(sim,u,a)
    if not len(x):return None
    i,d,h,c,w=locate(u,x,z)
    assert np.max(abs(y[i]-h),initial=0)<.00025,(a['k'],np.max(abs(y[i]-h)))
    j,e,g,r,s=locate(v,x[i],z[i])
    if not len(j):return None
    xx,zz=x[i[j]],z[i[j]]
    col,row,depth=project(b,xx,zz,g)
    view=(abs(col)<=224)&(abs(row)<=224)&(depth>.1)&(np.hypot(xx-b['x'],zz-b['z'])<=4096)
    if not view.any():return None
    src=j[view]
    l,p=colour(before,c[src],w[src])
    m,t=colour(after,r[view],s[view])
    change=np.abs((m-l)*Y).sum(1)
    luma=np.abs(((m-l)*Y).sum(1))
    yy=abs(h[src]-g[view])
    def point(idx):
        return dict(k=b['k'],delta=float(luma[idx]),rgbA=l[idx].tolist(),rgbB=m[idx].tolist(),
                    x=float(xx[view][idx]),z=float(zz[view][idx]),distance=float(dist[i[src]][idx]),
                    step=[int(d[src][idx]),int(e[view][idx])],vertical=float(yy[idx]))
    if retain is not None:
        retain.extend(point(i) for i in np.flatnonzero(luma.astype('<f4')>8))
    pair=point(luma.argmax())
    return dict(luma=luma,colour=change,height=yy,step=d[src]!=e[view],near=dist[i[src]]<80,
                middle=(dist[i[src]]>=80)&(dist[i[src]]<400),far=dist[i[src]]>=400,
                partial=p+t,peak=pair)

def describe(a):
    if not len(a):return dict(n=0)
    return dict(n=len(a),mean=float(a.mean()),p95=float(np.percentile(a,95)),
                p99=float(np.percentile(a,99)),peak=float(a.max()),
                over1=int((a>1).sum()),over4=int((a>4).sum()),over8=int((a>8).sum()))

def run(sim,arm,case):
    label=case+'_10_1_3'
    meta,_,rows=read(RESULTS/arm/label)
    curve=read_json(RESULTS/arm/'build.json').get('recovery17','off')
    if curve!='off':
        from settling17 import CANDIDATES,Recovery
        history=Recovery(*CANDIDATES[curve])
    seen=Counter()
    chunks=[]
    peaks=[]
    prev=None
    for r in rows:
        k=r['k']
        if k<meta['prepare'] or r['screen']&1:
            if curve!='off':
                if r['pressure']:q.rebuild(sim,r,None)
                history.step(r,selected(sim.draw if r['pressure'] else None,r))
            prev=None
            continue
        assert 'active' in r
        q.rebuild(sim,r,None)
        mask=selected(sim.draw,r)
        if curve!='off':r=history.step(r,mask)
        current=r,sim.draw.copy(),mask
        if prev is not None:
            p=prev[0]
            seen['consecutive']+=1
            if math.hypot(p['x']-r['x'],p['z']-r['z'])>48:
                seen['discontinuous']+=1
            else:
                result=evaluate(sim,prev,current)
                if result:
                    peaks.append(result['peak'])
                    arrived=r['done']!=0xffffffff
                    switched=not np.array_equal(p['active'],r['active']) or prev[2]!=current[2]
                    pressure=p['pressure']!=0 or r['pressure']!=0
                    seen.update(pairs=1,installed=int(arrived),cutOrPhase=int(switched),
                                underPressure=int(pressure),partialVertices=result['partial'])
                    d=result['luma']
                    chunks.append(np.rec.fromarrays([np.full(len(d),k,dtype='<u4'),
                        d.astype('<f4'),result['colour'].astype('<f4'),result['height'].astype('<f4'),
                        result['step'],result['near'],result['middle'],result['far'],
                        np.full(len(d),arrived),np.full(len(d),pressure),np.full(len(d),switched)],
                        names='k,luma,colour,height,step,near,middle,far,arrival,pressure,updated'))
                else:seen['noSharedTerrain']+=1
        prev=current
    if chunks:values=np.concatenate(chunks)
    else:
        assert seen['pairs']==0
        values=np.empty(0,dtype=[('k','<u4'),('luma','<f4'),('colour','<f4'),('height','<f4')]+
                        [(k,'?') for k in ('step','near','middle','far','arrival','pressure','updated')])
    folder=RESULTS/'motion17'/arm
    folder.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(folder/(label+'.npz'),samples=values)
    report=dict(arm=arm,label=label,recovery=curve,n=N,counts=dict(seen),statistics=summary(values),
                worst=sorted(peaks,key=lambda p:-p['delta'])[:10])
    save(folder/(label+'.json'),report)
    print(arm,case,seen['pairs'],seen['underPressure'],report['statistics']['all'],flush=True)
    return values,report

def summary(v):
    s=dict(all=describe(v['luma']),absoluteWeightedRGB=describe(v['colour']),height=describe(v['height']))
    for k in ('step','near','middle','far','arrival','pressure','updated'):
        s[k]=describe(v['luma'][v[k]])
    return s

def main(partial=False):
    sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
    counts=Counter()
    cases=[]
    data=[];normal=[];forced=[];jump=[]
    for arm,case in ROUTES:
        label=case+'_10_1_3'
        folder=RESULTS/'motion17'/arm
        if not ready(arm,label):
            if partial:continue
            raise FileNotFoundError((arm,label))
        if (folder/(label+'.json')).is_file():
            rep=read_json(folder/(label+'.json'))
            assert rep['recovery']==read_json(RESULTS/arm/'build.json').get('recovery17','off')
            v=np.load(folder/(label+'.npz'))['samples']
        else:v,rep=run(sim,arm,case)
        cases.append(rep)
        counts.update(rep['counts'])
        data.append(v)
        cap=np.array([r['cap'] for r in read(RESULTS/arm/label)[2]])
        k=v['k']
        ordinary=(cap[k]==7168)&(cap[k-1]==7168)
        normal.append(v[ordinary])
        if not ordinary.all():forced.append(v[~ordinary])
        if (cap[k]!=cap[k-1]).any():jump.append(v[cap[k]!=cap[k-1]])
    report=dict(tests=len(cases),counts=dict(counts),statistics=summary(np.concatenate(data)),cases=cases)
    for tag,group in [('nominal',normal),('artificial',forced),('capChange',jump)]:
        if group:report[tag]=summary(np.concatenate(group))
    save(RESULTS/'tables/motion17.json',report)
    print(len(cases),dict(counts),report['statistics']['all'],flush=True)

if __name__=='__main__':main('--partial' in sys.argv)
