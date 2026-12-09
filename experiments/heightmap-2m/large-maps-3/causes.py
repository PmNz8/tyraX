"""Classify actual triangle support without changing the historical score."""
from scenario import *
from surface import Cut
from common import name as oldname
from proof import Raster
from collections import Counter
def classify(obs,img,sim,display,q,t):
    # A vertex on an odd grid index depends on the minimum face phase.
    # Check the three vertices of the exact half-cell containing the reference hit.
    step=img['step'];hit=img['hit'];bad=hit&~img['credit'];s=abs(step).astype('i4')
    bins=np.array(CFG['visible']['maxStepByDistance'])
    req=bins[np.searchsorted(bins[:,0],img['reference']),1]
    out=obs.last[0];X=out[:,:,4];Z=out[:,:,5]
    want=set(sim.wanted)
    cnt=Counter();classified=Counter()
    for j,k in zip(*np.where(bad)):
        x=float(X[j,k]);z=float(Z[j,k]);h=int(s[j,k]);e=h.bit_length()-1
        a=min(int(x/h),32768//h-1);b=min(int(z/h),32768//h-1)
        flags=set()
        if not img['available'][j,k]:flags.add('source')
        if not img['shown'][j,k]:flags.add('coverage')
        if img['vertical'][j,k]>max(.25,.008*img['reference'][j,k]):flags.add('height')
        if h>req[j,k]:
            l=int(req[j,k]).bit_length()
            target=(l,int(x)//(4<<l),int(z)//(4<<l))
            flags.add('unpublished' if target in want else 'selection')
        if step[j,k]<0:
            i=a//8;m=b//8;node=(e+1,i,m)
            phase=display.get(node,0)
            if 0<phase<16:flags.add('moving')
            elif phase==16:
                if node not in want:flags.add('retiring')
                u=x/h-a;v=z/h-b
                for l,g in ((1,0),(0,1),((0,0)if u+v<=1 else (1,1))):
                    px=a%8+l;pz=b%8+g
                    if px%2==pz%2==0:continue
                    dx=-1 if px==0 else 1 if px==8 else 0
                    dz=-1 if pz==0 else 1 if pz==8 else 0
                    if not (dx or dz):continue
                    adj=(e+1,i+dx,m+dz);f=display.get(adj,0)
                    if f==16:continue
                    if f:flags.add('moving')
                    elif adj in want:flags.add('unpublished')
                    elif node in want:flags.add('stableSeam')
            if not flags.intersection(('moving','stableSeam','unpublished','retiring')):flags.add('unresolved')
        if flags.intersection(('moving','unpublished','retiring')):flags.discard('stableSeam')
        cnt.update(flags)
        primary=next((v for v in ('source','selection','unpublished','moving','retiring','stableSeam','coverage','height') if v in flags),'unresolved')
        classified[primary]+=1
    assert sum(classified.values())==int(q['hits']-q['credit'])
    return dict(overlap=dict(cnt),primary=dict(classified),wouldNeed=int(math.ceil(.95*q['hits'])-q['credit']),
                dormant=not(t['transition'] or t['pendingSurface'] or t['blendVertices']))
def diagnose(src,work,out):
    judge=Judge(src,work/'control');raster=Raster(work/'control')
    records=[]
    for rt in P['suite']:
        c=finalist('belt',rt);poses=route(rt,judge.src)
        prior=read(B/'results/dense'/(oldname(c)+'.json.gz'))
        which={e['start']+30:e for e in prior['events']}
        sim=Cut(src,work/'control',c,domain(32768))
        for i,p in enumerate(poses):
            t=sim.update(i,p)
            if i not in which:continue
            q,v,img=judge.assess(sim.draw,p,4096,sim.domain,sim.media.cache)
            assert q['ratio']==which[i]['at30']
            why=classify(judge,img,sim,sim.state,q,t)
            proof=raster.check(sim,p,img)
            if rt=='long' and i==3030:
                assert q['incomplete']==119 and why['dormant'] and abs(q['ratio']-.945169)<1e-6
            records.append(dict(route=rt,frame=i,label=which[i]['label'],quality=q,causes=why,
                errors={k:summary(a)for k,a in v.items()},stream=proof,
                work={k:t[k]for k in ('blendVertices','transition','pendingSurface','triangles','prepared','pins')}))
            if q['ratio']<.95:print(rt,i,why['primary'],why['wouldNeed'],why['dormant'],flush=True)
        sim.finish()
    dump(out/'diagnosis.json',records)
if __name__=='__main__':diagnose(*map(Path,sys.argv[1:4]))
