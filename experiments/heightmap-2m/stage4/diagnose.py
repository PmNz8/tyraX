"""Independent command checks, observer costs and morph diagnostics."""
from screen import *
from measure import quant
from observe import hashlib
from compact import MAIN

def verify_short(w,tag):
    setup(w)
    result={}
    for case in SHORT:
        ref=decode(archive3(w)/case)
        item=result[case]={}
        for label in ('','-repeat','-audit'):
            p=runs(w,tag+label)/case
            trial=decode(p)
            h,r,_,c,_=trial
            d=item[label[1:] or 'original']=short_run(trial,ref,case)
            if label=='-audit':
                d.update(boxChecks=h['eventCap'],commandChecks=h['memoryCap'])
                assert d['boxChecks'] and d['commandChecks']
            elif label=='-repeat':
                assert read(p/'guest/run.json')['image_sha256']==read(runs(w,tag)/case/'guest/run.json')['image_sha256']
            print(case,label or 'original',d['stats']['times']['work']['mean'],d['window']['times']['work']['mean'],
                  d['event']['work'],d.get('boxChecks'),d.get('commandChecks'),d['output'])
    save(w/'stage4/confirmation.json',result)
    return result

def probe(w,tag):
    import attribution as att
    result={}
    cuts={'flight':{'moving':(121,420)},'turn':{'hard':(1184,1196),'reversal':(1188,1189)},
          'pivot':{'first':(9,10),'firstTurn':(120,121),'short':(210,211),'hidden':(599,600),
                   'reveal':(600,601),'next':(601,602),'tail':(600,631)}}
    for label,path in [('Stage3',archive3(w)),('Stage4',runs(w,tag))]:
        for case in SHORT:
            h,r,m,c,raw=decode(path.with_name(path.name+'-probe')/case)
            _,light,_,cc,_=decode(path/case)
            assert np.array_equal(c,cc)
            details,ledger=att.read(h,r,raw)
            d=result[label+'/'+case]=dict(bytes=h['size'],ledger=len(ledger),**compare(light,r))
            for key,(a,b) in dict(all=(1,len(r)),**cuts[case]).items():
                num=b-a
                d[key]=dict(n=num,lightMean=sum(x['work'] for x in light[a:b])/MS/num,
                   workMean=sum(x['work'] for x in r[a:b])/MS/num,endMean=sum(x['end'] for x in r[a:b])/MS/num,
                   selfMs={k:sum(v[k] for v in details[a:b])/MS/num for k in att.SCOPES+['residual']},
                   total={k:sum(x[k] for x in details[a:b]) for k in ('bakedBuilds','bakedHits','retainedBuilds',
                    'retainedHits','copiedBytes','registered','allocations','boxBytes','vifQwords','launches','rejected',
                    'retainedBytes','allocatedBytes','scratchBytes','refreshes','stampHits','packets') if k in details[0]})
    return result

def morph(w,tag):
    src=archive3(w);dst=runs(w,tag)
    traces={};cuts={}
    for case in ('flight','turn','lap'):
        region=slice(121,420) if case=='flight' else slice(1184,1196)
        for prefix in ([''] if case=='lap' else ['','m0-']):
            k=prefix+case
            left=trace(src/(prefix+'trace-'+case))
            right=trace(dst/(prefix+'trace-'+case))
            assert np.array_equal(left[0],right[0])
            rec=traces[k]=dict(records=len(left[1]),identical=np.array_equal(left[1],right[1]),
                hashes=[hashlib.sha256(t[1].tobytes()).hexdigest() for t in (left,right)],work=[left[2],right[2]])
            if case=='lap':continue
            if prefix=='':on=left[1]
            else:
                assert np.array_equal(on[:,:2],left[1][:,:2])
                rec['changedWeights']=int(np.any(on[:,4:]!=left[1][:,4:],axis=1).sum())
            for arm,root in [('Stage3',src),('Stage4',dst)]:
                h,r,_,c,_=decode(root/k)
                assert np.array_equal(c,left[0])
                if arm=='Stage3':base=r
                else:rec.update(compare(base,r))
                d=cuts.setdefault(arm+'/'+case,{})
                if prefix=='':
                    d['ON']=metrics(r[region])
                else:
                    _,rows,_,xyz,_=decode(root/case)
                    assert np.array_equal(xyz,c)
                    d.update(M0=metrics(r[region]),differences=compare(rows,r))
    return cuts,traces

def observers(w,tag):
    src=archive3(w);dst=runs(w,tag)
    results={}
    for typ,group in [('film',['flight','turn','lap','cross','pressure-turn','recovery-cross']),('fast',['T2-1','T340-1']),
                     ('object',['central']),('live',['central']),('reveal',['pivot','release-pivot'])]:
        for case in group:
            key=typ if case=='central' else case
            d=results[key]={}
            for arm,root in [('Stage3',src),('Stage4',dst)]:
                p=root.with_name(root.name+'-'+typ)/case
                h,r,m,c,_=decode(p)
                if arm=='Stage3':camera=c;control=r
                else:
                    assert np.array_equal(camera,c)
                    d.update(compare(control,r))
                name={'lap':'circuit-1','recovery-cross':'cross','release-pivot':'pivot'}.get(case,case)
                _,rr,_,cc,_=decode(root/name)
                assert np.array_equal(cc[:len(c)],c)
                a=d[arm]=dict(mean=sum(x['work']for x in r[1:])/MS/(len(r)-1),
                   light=sum(x['work'] for x in rr[1:len(r)])/MS/(len(r)-1),observer=h['size'],heap=h['maxHeap'],
                   readback=quant([(x['read1']-x['read0'])/MS for x in r if x['read0']]),
                   counts={k:sum(x[k] for x in r[1:]) for k in ('warm','warmCount','cancel','flags','funding')},
                   maxBanks=max(x['journal'] for x in r),maxSlots=max(x['top']for x in r),
                   live=max(x['heap'] for x in m),reserved=max(x['heap']+x['free'] for x in m))
                if key=='release-pivot':
                    a.update(recyclesAfter=sum(x['warm'] for x in r[604:]),banksAfter=max(x['journal'] for x in r[604:]))
                if key=='recovery-cross':
                    a.update(firstLOD0=next(i for i in range(160,len(r)) if r[i]['tri0']))
    return results

def diagnose(w,tag):
    setup(w)
    old=archive3(w);dst=runs(w,tag)
    d=dict(probes=probe(w,tag),observers=observers(w,tag),extra={})
    d['morph'],d['traces']=morph(w,tag)
    poses=set()
    for case in SHORT:poses.update(map(bytes,decode(old/case)[3]))
    for case in ('cross','pressure-turn'):
        a,b=[decode(root/case) for root in (old,dst)]
        assert np.array_equal(a[3],b[3])
        d['extra'][case]=dict(unseen=len(set(map(bytes,a[3]))-poses),Stage3=boot(a[0],a[1],a[3]),
            Stage4=boot(b[0],b[1],b[3]),**compare(a[1],b[1]))
    save(w/'stage4/diagnostics.json',d)

if __name__=='__main__':
    w=Path(sys.argv[1]).resolve();tag=sys.argv[2];setup(w)
    if '--gate' in sys.argv:verify_short(w,tag)
    elif '--probe' in sys.argv:save(w/'stage4/probe.json',probe(w,tag))
    else:diagnose(w,tag)
