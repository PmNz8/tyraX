"""Compare replayed views, placement, terrain contacts and first-use times."""
from lab10 import *
from metrics7 import loadz
from quality7 import q,observe,pct
from detail8 import ok,gaps
from pose9 import projection,props
import statistics
def clock(rows,g):
    if g is None:return None
    r=rows[g];a=r['ms']-rows[0]['ms']
    return dict(i=r['i'],sinceFirst=a,mainMs=a+rows[0]['firstFlip']/MS)
def geometry(rows,values):
    passed=[ok(o,'geometric')for o in values]
    first=next((i for i,x in enumerate(passed)if x),None)
    stable=max((i+1 for i,x in enumerate(passed)if not x),default=0)
    return dict(n=len(rows),geometry=sum(passed),credit=sum(ok(x,'credit')for x in values),
        minimum=min(pct(x,'geometric')for x in values),gaps=gaps(passed),
        first=clock(rows,first),stable=clock(rows,stable if stable<len(rows)else None))
def placed(rows):
    def first(test):return clock(rows,next((i for i,x in enumerate(rows)if test(x)),None))
    def peak(test):
        if len(rows)<2:return 0
        return max(abs(test(x)-test(y))for x,y in zip(rows,rows[1:]))
    ground=lambda r:math.isfinite(r['ground'])and abs(r['actualHeight']-r['ground'])<=.25
    def support(r):return r['eye']-9.6*math.sin(math.radians(r['pitch']))-.1-.94*min(1,max(0,(r['h']-2)/3))-r['cameraRaise']-r['h']
    relative=[abs(support(r)-r['actualHeight'])for r in rows]
    return dict(first=clock(rows,0),firstExact=first(lambda x:math.isfinite(x['ground'])),
        firstContact=first(ground),firstAllowed=first(lambda r:r['reason']==0),firstMotion=first(lambda r:r['moved']>0),
        maxEyeStep=peak(lambda r:r['eye']),maxBaseStep=peak(lambda r:r['actualHeight']),
        maxModelStep=peak(lambda r:r['actorY']),worstOriginGap=max(relative),originMismatch=sum(a>.0001 for a in relative),
        airSupportGap=max((abs(r['actorY']-r['actualHeight']-r['h'])for r in rows if r['h']>=5),default=0),
        minEye=min(r['eye']-r['visible']for r in rows),denied=sum(r['reason']!=0 for r in rows),
        held=sum(r['reason']!=0 and r['asked']>0 for r in rows),
        holdMs=sum(r['dt']*1000 for r in rows if r['reason']and r['asked']>0))
def common(name):
    # Recast the control camera's rays on the candidate's actual publication.
    # No model occlusion, alternate LOD policy or alternative master.
    ma,_,ref=read(R/'base'/name.replace('@','2'))
    target=name.replace('@','10')
    m,_,rows=read(R/'live'/target)
    assert len(ref)==len(rows)
    sim=q.host(SRC,HOST);slots={};o=[]
    for r,view in zip(rows,ref):
        if r['done']!=NONE:slots[r['slot']]=q.triple(r['done'])
        sim.media.cache=set(slots.values());q.rebuild(sim,r,None)
        o.append(observe(sim,view,48,None,True)[0])
    def own(arm,ref,pol):
        actual=loadz(R/'quality'/arm/(name.replace('@',pol)+'.json.gz'))
        assert len(actual)==len(ref)
        return geometry(ref,[r['obs'][0]for r in actual])
    z=dict(control=own('base',ref,'2'),actual=own('live',rows,'10'),common=geometry(rows,o),
        maxDelta={k:max(abs(a[k]-b[k])for a,b in zip(rows,ref)) for k in ['px','pz','eye','x','z','yaw','pitch']})
    save(R/'common'/(target+'.json'),z)
    print(target,z['control']['geometry'],z['actual']['geometry'],z['common']['geometry'],z['maxDelta'])
def agreement(name):
    a=read(R/'base'/name.replace('@','2'));b=read(R/'live'/name.replace('@','10'))
    def check(f,g):
        assert len(f)==len(g)
        keys='px pz x z yaw pitch eye h heading dt clip sample phase actors decor submitted materials kindMask actualHeight tri n plan active'.split()
        return dict(n=len(f),different={k:sum(not np.array_equal(x[k],y[k])for x,y in zip(f,g))for k in keys},
                    eyeMax=max(abs(x['eye']-y['eye'])for x,y in zip(f,g)))
    return dict(prepare=check(a[2][:a[0]['prepare']],b[2][:b[0]['prepare']]),
        play=check(a[2][a[0]['prepare']:],b[2][b[0]['prepare']:]))
def support():
    path=Path(os.environ['H9_MEDIA'])/'scene.bin'
    assert sha(path)==load(R/'pin.json')['scene']
    points=np.fromfile(path,'<f4',90*287*3,offset=64+2*262144).reshape(90,287,3).astype('f8')
    data=load(N/'results/assets.json')
    radius=float(np.linalg.norm(points,axis=2).max())
    result={}
    for arm in ['base','live','proof','baseproof']:
        for f in sorted((R/arm).glob('*/summary.json')):
            name=f.parent.name;tag=name.split('_')[0]
            if len(name.split('_'))!=4 or name.split('_')[2:]!=['1','3']or tag.endswith(('-2','-3')):continue
            m,t,g=read(f.parent);prep=m['prepare']
            val=dict(all=placed(g),control=placed(g[prep:]))
            if prep:val['warmup']=placed(g[:prep])
            if m['check']:
                pos=projection(g,points)
                floor=[r for r in g if r['h']==2]
                # The root can move during slope fitting. For low poses also
                # test the rigid bounding sphere around its actual fitted origin.
                sphere=[]
                for r in g:
                    if r['h']>=5:continue
                    y=r['actorY']-r['eye']
                    pitch=math.radians(r['pitch']);fwd=9.6*math.cos(pitch)
                    up=fwd*math.sin(pitch)+y*math.cos(pitch);z=fwd*math.cos(pitch)-y*math.sin(pitch)
                    sphere.append(.5*z-abs(up)*math.cos(math.pi/6)-r['radius'])
                pos.update(sphereMinMargin=min(sphere,default=None),floorError=max((abs(r['clearance'])for r in floor),default=None),
                   minClear=min(r['clearance']for r in g),minDepth=min(r['minDepth']for r in g),vertices=287*len(g),
                   peakWallGap=max(r['baseError']for r in g),maxAnchorStep=max(r['drift']for r in g),
                   anchorStepInMotion=max(r['drift']for r in g[prep:]),poseHashes=len(set(r['pose']for r in g)),
                   firstSupport=next((r['i']for r in g if r['minDepth']>.1 and r['clearance']>=-.00015),None))
                val['pose']=pos
            if arm=='live':
                val['objects']=props(data,g[prep:],radius)
            result[arm+'/'+name]=val
    save(R/'placement.json',result)
if __name__=='__main__':
    for action in sys.argv[1:]:
        if action=='compare':
            keys=['speed%d-%d_@_1_3'%(v,i)for v in [20,40]for i in [1,2,3]]
            keys+=['pivot_@_1_3','mix_@_1_3','blind_@_1_3']
            save(R/'paired.json',{k:agreement(k)for k in keys})
        elif action=='support':support()
        else:common(action+'_@_1_3')
