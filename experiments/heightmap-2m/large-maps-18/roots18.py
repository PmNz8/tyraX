"""Independent XZ intersections with the submitted post-budget terrain packets."""
from measure18 import *
from audit18 import location,key32
import struct
ANCHOR=np.dtype([(k,'<f4')for k in ('x','y','z','size')]+[('word','<u4'),('flag','<u4')])

def intersections(x,z,v):
    # Sort tested X coordinates and index each triangle over just that interval.
    # A vertex on an edge can be reached from both faces. Keep the higher
    # surface and report any disagreement instead of counting both.
    order=np.argsort(x)
    a,b,c=v.transpose(1,2,0)
    first=np.searchsorted(x[order],v[:,:,0].min(1))
    last=np.searchsorted(x[order],v[:,:,0].max(1),side='right')
    num=last-first
    t=np.repeat(np.arange(len(a[0])),num)
    j=order[first[t]+np.arange(len(t))-(np.cumsum(num)-num)[t]]
    inside=(z[j]>=np.min(v[:,:,2],1)[t])&(z[j]<=np.max(v[:,:,2],1)[t])
    t,j=t[inside],j[inside]
    s=x[j]-a[0,t];r=z[j]-a[2,t]
    bx=b[0,t]-a[0,t];bz=b[2,t]-a[2,t]
    cx=c[0,t]-a[0,t];cz=c[2,t]-a[2,t]
    det=bx*cz-bz*cx
    good=det!=0
    d=np.where(good,det,1.)
    u=(s*cz-r*cx)/d;w=(r*bx-s*bz)/d
    keep=good&(u>=-1e-8)&(w>=-1e-8)&(u+w<=1.00000001)
    p=a[1,t]*(1-u-w)+b[1,t]*u+c[1,t]*w
    top=np.full(len(x),-np.inf);low=np.full(len(x),np.inf)
    np.maximum.at(top,j[keep],p[keep]);np.minimum.at(low,j[keep],p[keep])
    hit=np.isfinite(top)
    spread=(top[hit]-low[hit]).max(initial=0.)
    return top,hit,float(spread)

def ground(master,x,z):
    u=x/2;v=z/2
    i=u.astype(int);j=v.astype(int)
    a=u-i;b=v-j
    return np.where(a+b<=1,master[j,i]*(1-a-b)+master[j,i+1]*a+master[j+1,i]*b,
        master[j+1,i+1]*(a+b-1)+master[j+1,i]*(1-a)+master[j,i+1]*(1-b))

def targets(arm):
    b=doc(RESULTS/arm/'build.json')
    base=DATA/b['world18']
    sites=np.memmap(base/'sites.bin',mode='r',dtype='<u4',shape=(4096,4096))
    micro=np.memmap(base/'audit/herbs.bin',mode='r',dtype='u1',shape=(8192,8192))
    peak=np.array(doc(DATA/b['atlas18']/'peaks.json')['list'])
    master=np.memmap(MASTER,mode='r',dtype='<f4',shape=(16385,16385))
    return sites,micro,peak,master

def footing_data(build):
    out=DATA/build['atlas18']
    b=(out/'library.bin').read_bytes()
    magic,dim,n,w,t=struct.unpack_from('<5I',b)
    assert magic==0x1838424c and n==34
    at=64+dim*dim+2*1024+131072
    vertex=at+((24*n+63)//64)*64+((32*t+63)//64)*64
    feet={}
    for m in range(26,34):
        rec=struct.unpack_from('<6H3f',b,at+24*m)
        for lod in range(3):
            start,count=rec[2*lod:2*lod+2]
            points=np.ndarray((count,3),'<f4',buffer=b,offset=vertex+start*24,strides=(24,4))
            if build['settings18']['MODE']>=13:points=np.rint(points*512)/512
            feet[m,lod]=np.unique(points[points[:,1]<=rec[-2]+.01],axis=0).astype(float)
            assert len(feet[m,lod])>=3
    return feet,doc(out/'peaks.json').get('skirts',[])

def rings(k,spike,word,peaks,feet,skirts,frame,tri):
    out=[]
    for j in np.nonzero(spike>=64)[0]:
        lod=int(spike[j]-64)
        i=int(word[j])
        x,y,z,scale,c,s,m,_=peaks[i]
        p=feet[int(m),lod]
        drop=(skirts[i] if lod==2 else 4 if lod==1 else 0)if skirts else 0
        q=p*scale
        a=x+c*q[:,0]-s*q[:,2]
        b=z+s*q[:,0]+c*q[:,2]
        top,hit,spread=intersections(a,b,tri)
        gap=(q[:,1]+y-drop-top)[hit]
        item=dict(k=k,id=i,lod=lod,metres=float(np.hypot(x-frame['x'],z-frame['z'])),
            count=len(p),hits=int(hit.sum()),positive=int((gap>0).sum()),drop=drop,
            maxGap=float(gap.max())if len(gap) else None)
        out.append(item)
    return out

def check(arm,label,source=None):
    if source is None:source=targets(arm)
    sites,micro,peaks,master=source
    f=RESULTS/arm/label
    _,_,r,l=load(f)
    fields=['k','x','z','y','flag','id','size','camera','actor','master','surface','wedge','word']
    bunch=[];witnesses=0;worst=0.;ring=[]
    b=doc(f.parent/'build.json')
    feet,skirts=footing_data(b)
    if b['settings18']['MODE']<11:skirts=[]
    with gzip.open(f/'H6.xyz.gz') as xyz,gzip.open(f/'H18.sites.gz') as trace:
        for index,v in enumerate(r):
            if not v['witness']:continue
            k,n=struct.unpack('<2I',trace.read(8))
            assert k==index==v['k']
            actual=np.frombuffer(trace.read(24*n),dtype=ANCHOR)
            tri=np.frombuffer(xyz.read(48*v['tri']),'<f4').reshape(-1,3,4).astype(float)
            tri[:,:,[0,2]]+=16384.
            if v['screen']&1:continue
            witnesses+=1
            q=l[k]
            assert n==sum(int(q[key]) for key in 'herbs peaks near mid far tree1 rock1 ground'.split())
            if not n:continue
            flag=actual['flag'];word=actual['word'];model=word>>16&31
            x,y,z,size=(actual[s].astype(float) for s in ('x','y','z','size'))
            close=flag<16;herb=(flag&16)!=0;spike=(flag&64)!=0;group=(flag&32)!=0
            assert np.all(close|herb|group|spike)
            model[herb]=np.where((word[herb]-1)%4==3,16,23+(word[herb]-1)%4)
            model[spike]=peaks[word[spike],6].astype('u4')
            model[group]=110+((word[group]>>21)&7)
            h=ground(master,x,z)
            # Rock knots are deliberately embedded on inclines.
            fix=np.where(group&(model>=114),np.where(flag==36,1.1,np.where(flag==37,2.3,3.2)),0.)
            assert np.all(np.abs((h-y-fix)[group])<.126)
            assert np.all(np.abs(h[close]-y[close])<.0081)
            assert np.all(np.abs(h[herb]-y[herb])<.0002)
            assert np.allclose(peaks[word[spike],:4],np.column_stack((x,y,z,size))[spike],atol=.00011,rtol=0.)
            for mask,step,table in ((close,8,sites),(herb,4,micro)):
                i=x[mask].astype(int)//step;j=z[mask].astype(int)//step
                a,b=location(i,j,step==4)
                assert np.all(a==x[mask])and np.all(b==z[mask])
                assert np.all(table[j,i]==word[mask])
            assert np.all(np.abs(size[close]-(.72+.082*((word[close]>>25)&7)))<1e-5)
            top,hit,gap=intersections(x,z,tri)
            worst=max(gap,worst)
            if np.any(spike):ring.extend(rings(k,flag,word,peaks,feet,skirts,v,tri))
            top[~hit]=np.nan
            camera=np.hypot(x-v['x'],z-v['z'])
            actor=np.hypot(x-v['px'],z-v['pz'])
            wedge=np.abs((np.degrees(np.arctan2(z-v['z'],x-v['x']))-v['yaw']+180)%360-180)
            data=np.column_stack((np.full(n,k),x,z,y,flag,model,size,camera,actor,h,top,wedge,word))
            bunch.append(data)
        assert not xyz.read(1) and not trace.read(1)
    assert witnesses
    d=np.vstack(bunch) if bunch else np.empty((0,len(fields)))
    a={field:d[:,i]for i,field in enumerate(fields)}
    summary=dict(arm=arm,label=label,witnesses=witnesses,maxContactSpread=worst,
        sources={q:sha(f/q) for q in ('H18.sites.gz','H6.xyz.gz','H6.bin.gz','H18.bin.gz')},counts=stats(a))
    save(RESULTS/'rings18'/arm/(label+'.json'),ring)
    own=RESULTS/'roots18'/arm;own.mkdir(parents=True,exist_ok=True)
    path=own/(label+'.npz')
    if not path.exists():np.savez_compressed(path,**a)
    else:
        with np.load(path) as old:assert all(np.array_equal(old[k],v,equal_nan=True) for k,v in a.items())
    save(own/(label+'.json'),summary)
    print(arm,label,witnesses,len(d),'spread',worst,flush=True)
    return summary

def stats(a):
    p=a['flag'];d=a['actor']
    parts=[('mesh',p<8),('herbs',(p>=16)&(p<32)),('near30',(p==8)&(d<30)),
        ('d30_80',(p==8)&(d>=30)&(d<80)),('d80plus',(p==8)&(d>=80)),
        ('stands4',p==36),('stands5',p==37),('stands6',p==38),('summits',p>=64)]
    out={}
    for name,pick in parts:
        ok=pick&np.isfinite(a['surface'])
        dy=a['y'][ok]-a['surface'][ok]
        t=np.abs(dy)
        if not pick.any():continue
        row=dict(n=int(pick.sum()),hits=len(t),inside=int((pick&~ok&(a['wedge']<=24)).sum()))
        if len(t):
            row.update(p95=float(np.quantile(t,.95)),peak=float(t.max()),rise=float(dy.max()),sink=float(dy.min()),
                over25cm=int((dy>.25).sum()),over1m=int((dy>1).sum()))
        out[name]=row
    return out

if __name__=='__main__':
    arm=sys.argv[1]
    src=targets(arm)
    for label in sys.argv[2:]:check(arm,label,src)
