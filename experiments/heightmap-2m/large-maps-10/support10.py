"""Independent rigid-pose and building-anchor checks on host-rebuilt published tiles."""
from observe10 import *
from sites10 import compiled
from collections import Counter
def sample(tiles,x,z):
    # Find leaf footprints geometrically, without the guest's quadtree lookup.
    x,z=np.atleast_1d(x).astype('f8'),np.atleast_1d(z).astype('f8')
    sel=(tiles[:,0]<=x.max())&(tiles[:,1]<=z.max())&(tiles[:,0]+4*tiles[:,2]>x.min())&(tiles[:,1]+4*tiles[:,2]>z.min())
    a=tiles[sel].astype('f8')
    u=(x[:,None]-a[:,0])/a[:,2]
    v=(z[:,None]-a[:,1])/a[:,2]
    valid=(u>=0)&(u<4)&(v>=0)&(v<4)
    assert (valid.sum(1)==1).all()
    i,j=np.where(valid);u=u[i,j];v=v[i,j]
    idx=4+u.astype(int)+5*v.astype(int)
    u%=1;v%=1
    return np.where(u+v<=1,(1-u-v)*a[j,idx]+u*a[j,idx+1]+v*a[j,idx+5],
                    (u+v-1)*a[j,idx+6]+(1-u)*a[j,idx+5]+(1-v)*a[j,idx+1])
def selected(r,sites,cap):
    x=sites[:,0]-np.float32(r['x']);z=sites[:,1]-np.float32(r['z'])
    yaw=math.radians(r['yaw']);s,c=np.float32(math.sin(yaw)),np.float32(math.cos(yaw))
    f=x*c+z*s;d=x*x+z*z
    ok=(d<=170**2)&(f>=-14)&(np.abs(c*z-s*x)<=f*.76+23+np.float32(r['eye']-r['actualHeight'])*.8)
    return np.flatnonzero(ok)[np.argsort(d[ok],kind='stable')[:cap]]
def anchors(arm,name,sites,models):
    sim=q.host(SRC,HOST);m,_,rows=read(R/arm/name);cap=load(R/arm/'build.json')['objects']
    old={};seen=set();count=Counter();drift=[];correction=[];mismatches=[];previous={}
    for r in rows:
        q.rebuild(sim,r,None)
        indices=selected(r,sites,cap)
        if len(indices)!=r['submitted'] or sum(models[j]for j in indices)!=r['decor']:mismatches.append(r['i'])
        now={}
        if len(indices):
            y=sample(sim.draw,*sites[indices].T)
            now=dict(zip(map(int,indices),map(float,y)))
        changed=0.
        for j,h in now.items():
            if j in old:
                delta=abs(h-old[j]);changed=max(changed,delta)
                if delta>.0001:drift.append([r['i'],j,delta])
            elif j in seen:
                count['returns']+=1
                correction.append(abs(h-previous[j]))
            seen.add(j)
        count['visits']+=len(now)
        if r['i']<0:count['preparation']+=len(now)
        if abs(changed-r['drift'])>.0001:count['disagree']+=1
        previous.update(now);old=now
    def changes(values):
        return dict(n=len(values),peak=max(values,key=lambda v:v[-1],default=None),over10cm=sum(v[-1]>.1 for v in values))
    return dict(observed=len(rows),sites=len(seen),visits=dict(count),mismatches=mismatches,
        prep=changes([v for v in drift if v[0]<0]),play=changes([v for v in drift if v[0]>=0]),
        maxWhileAbsent=max(correction,default=0),maxGuest=max(r['drift']for r in rows))
def low(arm,name,points):
    sim=q.host(SRC,HOST);m,_,rows=read(R/arm/name)
    last=None;prior=None;state=None;blend=0;checks=[]
    for r in rows:
        k=r['clip'];start=[0,30,55,70][k];size=[30,25,15,20][k]
        if state is not None and state!=k:blend=.18;prior=last
        state=k;i=r['sample'];w=r['phase']
        p=points[start+i]*(1-w)+points[start+(i+1)%size]*w
        if blend>0:
            p=p+(prior-p)*(blend/.18)
            blend=max(0.,blend-r['dt'])
        last=p
        if r['h']>=5:continue
        q.rebuild(sim,r,None)
        px,pz=r['px'],r['pz'];h=r['h'];lift=(h-2)/3
        t=math.radians(r['heading']);sx,cx=math.sin(t),math.cos(t)
        world=p@np.array([[-sx,0,cx],[0,1,0],[-cx,0,-sx]])
        xa,xb,za,zb=sample(sim.draw,[px-1,px+1,px,px],[pz,pz,pz-1,pz+1])
        normal=np.array([(xa-xb)*(1-lift)/2,1,(za-zb)*(1-lift)/2]);normal/=np.linalg.norm(normal)
        # Rodrigues rotation taking vertical onto the reconstructed normal.
        x,z=normal[0],normal[2]
        cross=np.array([[0,x,0],[-x,0,-z],[0,z,0]])
        xyz=world@(np.eye(3)+cross+cross@cross/(1+normal[1])).T
        xyz[:,0]+=px;xyz[:,2]+=pz
        surface=sample(sim.draw,xyz[:,0],xyz[:,2])
        root=(surface-xyz[:,1]).max()*(1-lift)+lift*(sample(sim.draw,px,pz)[0]+5)
        xyz[:,1]+=r['actorY']
        residual=(xyz[:,1]-surface).min()
        yaw,pitch=map(math.radians,(r['yaw'],r['pitch']))
        tx,ty,tz=(xyz-[r['x'],r['eye'],r['z']]).T
        f=tx*math.cos(yaw)+tz*math.sin(yaw)
        depth=f*math.cos(pitch)-ty*math.sin(pitch)
        side=tz*math.cos(yaw)-tx*math.sin(yaw)
        up=f*math.sin(pitch)+ty*math.cos(pitch)
        fractions=np.maximum(abs(side),abs(up))/(depth*math.tan(math.pi/6))
        peak=fractions.max()
        limit=depth*math.tan(math.pi/6)
        outside=any((a>limit).all()for a in (side,-side,up,-up))
        checks.append(dict(step=r['i'],feet=h==2,diff=float(abs(root-r['actorY'])),near=float(depth.min()),
             projection=float(peak),height=float(residual),vsEE=float(abs(residual-r['clearance']))if m['check']else None,
             clipped=int((fractions>1).sum()),outside=outside,pitch=r['pitch'],raiseMetres=r['cameraRaise'],px=px,pz=pz))
    if not checks:return None
    return dict(low=len(checks),floor=sum(x['feet']for x in checks),maxSupportDelta=max(x['diff']for x in checks),
        maxDepthFraction=max(x['projection']for x in checks),minDepth=min(x['near']for x in checks),
        outside=sum(x['projection']>1 for x in checks),
        edge=[x['step']for x in checks if x['clipped']],fullyOutside=[x['step']for x in checks if x['outside']],
        withinPad=sum(-10<=x['pitch']<=65 for x in checks),
        clippedWithinPad=[x['step']for x in checks if -10<=x['pitch']<=65 and x['clipped']],
        worstFrame=max(checks,key=lambda x:x['clipped']),worstSupport=max(checks,key=lambda x:x['diff']),
        maxResidualDelta=max(x['vsEE']for x in checks)if m['check']else None,
        minClearance=min(x['height']for x in checks),floorError=max((abs(x['height'])for x in checks if x['feet']),default=0))
if __name__=='__main__':
    data=load(N/'results/assets.json')
    src=Path(os.environ['H9_MEDIA'])/'scene.bin'
    assert sha(src)==load(R/'pin.json')['scene']
    points=np.fromfile(src,'<f4',90*287*3,offset=64+2*262144).reshape(90,287,3).astype('f8')
    out=R/'support.json';results=load(out) if out.exists()else {}
    for arm in sys.argv[1:]:
        if arm in ('base','live'):
            pol=2 if arm=='base'else 10
            for case in ['start','mix','pressure','fault']:
                name=f'{case}_{pol}_1_3'
                result=low(arm,name,points)
                results[arm+'/'+name]=dict(low=result)
                save(out,results)
                print(arm,name,result['outside'],result['maxSupportDelta'],flush=True)
            continue
        sites=data['instances']+ (load(R/'sites.json')['extra']if load(R/arm/'build.json')['objects']>16 else [])
        coords=np.array([[p['x'],p['z']]for p in sites],'f4')
        if len(sites)>170:coords[170:]=compiled(sites[170:])
        models=[data['objects'][p['kind']]['variants'][1]['triangles']for p in sites]
        for f in sorted((R/arm).glob('*/summary.json')):
            name=f.parent.name;key=arm+'/'+name
            if key in results and not results[key].get('mismatches') and (not results[key].get('low') or 'withinPad'in results[key]['low']):continue
            if arm.startswith('id')or load(f)['meta']['check']:
                info=anchors(arm,name,coords,models)
                if not arm.startswith('id'):info['low']=low(arm,name,points)
                results[key]=info;save(out,results);print(key,info,flush=True)
