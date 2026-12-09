"""Evaluate short screens, exclusive renderer timers and the four morph arms."""
from qualify import *
import hashlib,zipfile

ARMS=('Compact','Stage3')
CANDIDATES=('control1','control2','control3','box','copy','blend','pack',WIN)
SHORT=('flight','turn','pivot')

def original(w):
    loc=w/'stage3/ref'
    archive=OLD/'results/measurements.zip'
    assert sha(archive)==read(OLD/'recovery/manifest.json')['artifacts']['../results/measurements.zip']
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if name.startswith('runs/s2-compact') and not (loc/name).exists():z.extract(name,loc)
    return loc/'runs/s2-compact'

def current(w,name=WIN):return w/'runs'/('s3-'+name)

def event(r,f):
    d=r[f]
    return dict(frame=f,**{k:d[k]/MS for k in ('work','end','select','prepare','visit','service','poll','submit','decode','period','late')},
      **{k:d[k] for k in ('triangles','packages','records','transaction','job','funding','sent','returns','maxReturn','first','ready','flags')},
      patches=sum(d[f'drawn{i}'] for i in range(7)),windows={str(n):sum(s['work'] for s in r[f:f+n])/MS for n in (3,31)})

def pivots(rows,cams):
    # Find a horizontal reversal without relying on a frame number.
    v=cams[:,[3,5]].astype(float)-cams[:,[0,2]]
    length=np.linalg.norm(v,axis=1)
    dot=(v[:-1]*v[1:]).sum(axis=1)/np.maximum(length[:-1]*length[1:],1.e-10)
    same=np.all(cams[:-1,:3]==cams[1:,:3],axis=1)
    indices=np.flatnonzero(same&(dot<-.99999))+1
    return [dict(**event(rows,int(i)),before=cams[i-1].tolist(),after=cams[i].tolist(),
          yawCosine=float(dot[i-1])) for i in indices]

def screens(w):
    reference=original(w)
    result={}
    for case in SHORT:
        ref='circuit-1' if case=='pivot' else case
        _,base,_,c,_=decode(reference/ref)
        for tag in CANDIDATES:
            p=current(w,tag)/case
            h,r,_,cc,_=decode(p)
            assert np.array_equal(c[:len(r)],cc)
            delta=differences(base[:len(r)],r)
            d=metrics(r[1:])
            first=next(i for i,x in enumerate(r) if not x['flags'])
            reveal=pivots(r,cc)
            d.update(changes=delta,heap=h['maxHeap'],first=event(r,first),pivots=reveal,
                     highlight=event(r,600 if case=='pivot' else 1188 if case=='turn' else first))
            result[tag+'/'+case]=d
            print(tag,case,round(d['times']['work']['mean'],5),round(d['highlight']['work'],4),list(delta))
    return result

def probes(w,arms):
    import attribution as att
    result={}
    for arm in arms:
        for case in SHORT:
            path=current(w,('base' if arm=='Compact' else WIN)+'-probe')/case
            h,r,_,c,raw=decode(path)
            detail,ledger=att.read(h,r,raw)
            _,light,_,cam,_=decode(current(w,'control1' if arm=='Compact' else WIN)/case)
            assert np.array_equal(c,cam)
            def window(a,b):
                return dict(n=b-a,lightMean=sum(x['work'] for x in light[a:b])/MS/(b-a),
                 workMean=sum(x['work'] for x in r[a:b])/MS/(b-a),endMean=sum(x['end'] for x in r[a:b])/MS/(b-a),
                 selfMs={k:sum(v[k] for v in detail[a:b])/MS/(b-a) for k in att.SCOPES+['residual']},
                 total={k:sum(x[k] for x in detail[a:b]) for k in ('bakedBuilds','bakedHits','retainedBuilds',
                    'retainedHits','copiedBytes','registered','allocations','boxBytes','vifQwords','launches','rejected') if k in detail[0]})
            areas={'all':(1,len(r))}
            if case=='pivot':areas.update(first=(9,10),initial=(300,301),hidden=(599,600),reveal=(600,601),next=(601,602),tail=(600,631))
            if case=='flight':areas.update(moving=(121,420))
            if case=='turn':areas.update(hard=(1184,1196),reversal=(1188,1189))
            result[arm+'/'+case]=dict(bytes=h['size'],ledger=len(ledger),changes=differences(light,r),
                **{k:window(*region) for k,region in areas.items()})
    return result

def trace(path):
    h,r,m,c,data=decode(path)
    n,lost=np.frombuffer(data,'<u4',2,h['offset'])
    assert not lost
    a=np.frombuffer(data,'<u4',int(n)*6,h['offset']+8).reshape(-1,6)
    return c,a,metrics(r[1:])['times']['work']

def morph(w,src,dst):
    cases={};traces={}
    for case in ('flight','turn','lap'):
        camera,entries,time=trace(src/('trace-'+case))
        cc,currentEntries,trial=trace(dst/('trace-'+case))
        assert np.array_equal(camera,cc)
        traces[case]=dict(records=len(entries),identical=np.array_equal(entries,currentEntries),
             original=hashlib.sha256(entries.tobytes()).hexdigest(),final=hashlib.sha256(currentEntries.tobytes()).hexdigest(),
             work={ARMS[0]:time,ARMS[1]:trial})
        if case=='lap':continue
        region=slice(121,420) if case=='flight' else slice(1184,1196)
        for arm,folder,on in zip(ARMS,(src,dst),(entries,currentEntries)):
            h,r,_,c,_=decode(folder/case)
            hh,rr,_,mc,_=decode(folder/('m0-'+case))
            oc,off,ot=trace(folder/('m0-trace-'+case))
            assert all(np.array_equal(c,x) for x in (cc,mc,oc))
            assert np.array_equal(on[:,:2],off[:,:2])
            cases[arm+'/'+case]=dict(ON=metrics(r[region]),OFF=metrics(rr[region]),changes=differences(r,rr),
                 matchedAddresses=len(on),changedWeights=int(np.any(on[:,4:]!=off[:,4:],axis=1).sum()),offTraceMean=ot['mean'])
    return cases,traces

def observers(w,src,dst):
    result={}
    for k in ['flight','turn','lap','cross','pressure-turn','recovery-cross','T2-1','T340-1','pivot','release-pivot','live','object']:
        v=result[k]={}
        mode='fast' if k.startswith('T') else 'reveal' if 'pivot' in k else k if k in ('live','object') else 'film'
        case='central' if mode in ('live','object') else k
        for arm,root in zip(ARMS,(src,dst)):
            prefix=current(w,'base') if arm=='Compact' and mode in ('live','reveal') else root
            folder=prefix.with_name(prefix.name+'-'+mode)/case
            h,r,_,c,_=decode(folder)
            if arm=='Compact':rc,cam=r,c
            else:
                assert np.array_equal(c,cam)
                v['changes']=differences(rc,r)
            normal={'lap':'circuit-1','recovery-cross':'cross','release-pivot':'pivot'}.get(case,case)
            if normal=='pivot' and arm=='Compact':base=current(w,'control1')
            else:base=root
            _,rr,_,cc,_=decode(base/normal)
            assert np.array_equal(cc[:len(c)],c)
            v[arm]=dict(mean=float(np.mean([x['work']/MS for x in r[1:]])),
                referenceMean=float(np.mean([x['work']/MS for x in rr[1:len(c)]])),bytes=h['size'],
                readback=quant([(x['read1']-x['read0'])/MS for x in r if x['read0']]),changed=differences(rr[:len(c)],r),
                counts={k:sum(x[k] for x in r[1:]) for k in ('warm','warmCount','cancel','flags','funding')},
                maxBanks=max(x['journal'] for x in r),maxSlots=max(x['top'] for x in r),
                firstLOD0=next((i for i in range(160,len(r)) if r[i]['tri0']),None))
    return result

def main(w,quick):
    setup(w)
    src=original(w);dst=current(w)
    s=dict(screens=screens(w),probe=probes(w,ARMS[:1] if quick else ARMS))
    if not quick:
        s['M0'],s['traces']=morph(w,src,dst)
        s['observers']=observers(w,src,dst)
        s['stress']={}
        poses=set()
        for case in SHORT:poses.update(map(bytes,decode(current(w,'control1')/case)[3]))
        for case in ('cross','pressure-turn'):
            a=decode(src/case);b=decode(dst/case)
            assert np.array_equal(a[3],b[3])
            s['stress'][case]=dict(**{arm:boot(p[0],p[1],p[3]) for arm,p in zip(ARMS,[a,b])},
                changes=differences(a[1],b[1]),unseen=len(set(map(bytes,a[3]))-poses))
    save(w/'stage3'/('short.json' if quick else 'diagnostics.json'),s)

if __name__=='__main__':main(Path(sys.argv[1]).resolve(),'--short' in sys.argv)
