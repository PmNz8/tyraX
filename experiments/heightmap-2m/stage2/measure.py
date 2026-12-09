"""Read the pinned H2 evidence, with the original EE timing and heap contract."""
from lab import BASE,HERE,MAIN,Path,sys,sha,write,subprocess,json
from analyze import setup,decode
from reduce import MS,quant,summary
import numpy as np
import hashlib,zipfile,os,re,itertools
from collections import Counter

def read(f):return json.loads(f.read_bytes())
def save(f,data):write(f,json.dumps(data,indent=2,allow_nan=False)+"\n")
def frozen(w):
    f=w/'stage2/frozen'
    src=BASE/'results'
    with zipfile.ZipFile(src/'measurements.zip') as archive:
        for entry in archive.namelist():
            if entry.startswith('runs/') and entry.split('/')[1] in ('H2','small','pressure','object'):
                if not (f/entry).is_file():archive.extract(entry,f)
    return f/'runs'

def profile(p):
    settings=(p/'guest/settings.ini').read_text(encoding="utf-8-sig").splitlines()
    lines=[x for x in settings if ":\\" not in x and not x.startswith("PINESlot =")]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()

def differences(a,b):
    keys="cut triangles packages records flags hash transaction job funding page generation warm warmCount ready reasons scan progress tags crc sent maxAge returns cancel full".split()
    keys+=[f"{prefix}{i}" for prefix in ("tri","drawn") for i in range(7)]
    assert len(a)==len(b)
    result={}
    for k in keys:
        changes=[i for i,(x,y) in enumerate(zip(a,b)) if x[k]!=y[k]]
        if changes:result[k]=dict(count=len(changes),first=changes[:10])
    return result

def metrics(r):
    d=summary(r)
    d['patches']=sum(sum(x[f'drawn{i}'] for i in range(7)) for x in r)
    d['times']['submitEnd']=quant([(x['submit']+x['end'])/MS for x in r])
    d['times']['wait']=quant([x['wait']/MS for x in r])
    d['times']['work']['total']=sum(x['work'] for x in r)/MS
    d['times']['select']['total']=sum(x['select'] for x in r)/MS
    return d

def boot(h,r,c):
    peak=max(range(1,len(r)),key=lambda i:r[i]['work'])
    first=next((i for i,v in enumerate(r) if not v['flags']),None)
    events=[]
    for over,g in itertools.groupby(range(1,len(r)),lambda i:r[i]['work']>10*MS):
        if over:
            ids=list(g);events.append([ids[0],len(ids)])
    out=dict(peakIndex=peak,peak=r[peak],runs=events,header=h,camera=hashlib.sha256(c.tobytes()).hexdigest(),
             startup=dict(read=h['posBase']/MS,bounds=h['colorBase']/MS,setup=h['store']/MS,root=r[0]['root']/MS,
               work=r[0]['work']/MS,firstEnd=(r[0]['set']+r[0]['ended'])/MS,firstPlan=first,
               planEnd=(r[first]['set']+r[first]['ended'])/MS if first is not None else None))
    out['speed']=float(np.linalg.norm(np.diff(c[:,[0,2]].astype(float),axis=0),axis=1).sum()*MS*1000/(r[-1]['set']-r[0]['set']))
    if h['count']==1500:
        out['straight']=float(np.abs(np.diff(c[120:1321,0].astype(float))).sum()*MS*1000/(r[1320]['set']-r[120]['set']))
    out.update(metrics(r[1:]))
    return out

def symbols(w,label):
    obj=w/'stage2'/label/'build/H2.elf.sym'
    if not obj.exists():return read(obj.parent/'static.json')
    nm=Path(os.environ['PS2DEV'])/'ee/bin/mips64r5900el-ps2-elf-nm.exe'
    text=subprocess.check_output([nm,'-S','-C',obj],text=True)
    owned={k:int(n,16) for n,k in re.findall(r'^\w+ (\w+) [BbDdVRru] ((?:heightflight::|h2::|h2trace::|T2m::HM_0_HEIGHTS).*)$',text,re.M)}
    assert owned['T2m::HM_0_HEIGHTS']==1052676 and owned['heightflight::selection::contacts']==4356
    save(obj.parent/'static.json',owned)
    return owned

def paired(stat,data,zero):
    h,r,m,c,_=data
    z,zr,zm,zc,_=zero
    assert np.array_equal(c,zc) and h['size']==z['size'] and z['noTerrain'] and not h['noTerrain']
    assert [a['frame'] for a in m]==[b['frame'] for b in zm]
    stack=max(x['stack'] for x in m)
    vals=[dict(frame=a['frame'],live=stat+a['stack']+a['heap']-b['heap'],
          reserved=stat+a['stack']+a['heap']+a['free']-b['heap']-b['free'],
          heap=a['heap'],high=a['high'],logical=r[a['frame']]['top'],banks=r[a['frame']]['journal'])
          for a,b in zip(m,zm)]
    return dict(static=stat,stack=stack,observer=h['size'],
           live=max(x['live'] for x in vals),reserved=max(x['reserved'] for x in vals),
           watermark=stat+stack+max(x['heapHigh']-y['heapHigh'] for x,y in zip(r,zr)),
           envelope=stat+stack+h['maxHeap']-min(x['heap'] for x in zm),
           observed={k:max(x[k] for x in m) for k in m[0]},
           livePeak=max(vals,key=lambda x:x['live']),reservedPeak=max(vals,key=lambda x:x['reserved']),
           laps=[v for v in vals if v['frame']%3660==3659],
           paired=quant([(x['work']-y['work'])/MS for x,y in zip(r[1:],zr[1:])]))

def merge(rows,boots):
    d=metrics(rows)
    lengths=[n for run in boots for _,n in run['runs']]
    assert sum(lengths)==d['above10']
    d.update(longestRun=max(lengths,default=0),runLengths=dict(Counter(lengths)))
    return d

def reduce(w):
    setup(w)
    ref=frozen(w)
    path=w/'runs'
    old=read(BASE/'results/summary.json')
    meta=read(BASE/'results/manifest.json')
    out=dict(controls={},screens={},main={},difference={},windows={},M0={},stress={},traces={})
    for arm,folder,sym in [('H2',ref/'H2',old['symbols']),('compact',path/'s2-compact',symbols(w,'compact'))]:
        allRows=[];records={};routes={};memory={}
        for route in ['T1','T2','T320','T340','circuit']:
            cases=[k for k in MAIN if k.startswith(route+'-')]
            rows=[]
            zeroFolder=path/'s2-base' if arm=='H2' and route in ('T320','T340') else folder
            zero=decode(zeroFolder/('zero-'+route))
            for case in cases:
                h,r,m,c,b=data=decode(folder/case)
                assert all(x['cut']==sum((x[f'tri{i}']//2)<<(2*i) for i in range(7))<=262144 for x in r)
                records[case]=boot(h,r,c)
                if arm=='compact':
                    assert records[case]['camera']==old['cases'][case]['camera']
                    out['difference'][case]=differences(decode(ref/'H2'/case)[1],r)
                memory[case]=paired(sum(sym.values()),data,zero)
                if arm=='H2' and case in old['ram']:
                    assert all(old['ram'][case][k]==memory[case][k] for k in ('live','reserved','watermark','envelope'))
                if case.endswith('-1'):
                    windows={'T1':[('turn',1184,1196)],'T2':[('settled',1800,1920),('restart',1920,2400)],
                     'circuit':[('rotate',660,840),('corner',840,1020),('inside',1020,1110),('ascent',1430,1680),
                     ('high',1680,2690),('descent',2690,2940),('return',2940,3000),('late',3480,3660)]}
                    for key,x,y in windows.get(route,[]):out['windows'].setdefault(arm,{})[key]=metrics(r[x:y])
                rows.extend(r[1:])
            routes[route]=merge(rows,[records[k] for k in cases])
            allRows.extend(rows)
        full=merge(allRows,records.values())
        assert full['n']==64488
        if arm=='H2':
            assert full['times']['work']['p99']==old['pooled']['times']['work']['p99'] and full['above10']==346
        out['main'][arm]=dict(boots=records,routes=routes,pooled=full,symbols=sym,memory=memory)
        print(arm,full['times']['work'],full['above10'],full['times']['select'],max(x['envelope'] for x in memory.values()),flush=True)
        del allRows
    if "--primary" in sys.argv:
        save(w/"stage2/primary.json",out)
        return
    for case in ('flight','turn'):
        h,r,m,c,_=decode(ref/'H2'/case)
        for label in ('verify2','s2-grid','s2-resident','s2-direct','s2-compact'):
            folder=path/label/case
            hh,rr,mm,cc,_=decode(folder)
            assert np.array_equal(c,cc)
            delta=differences(r,rr)
            if label=='verify2':
                assert read(folder/'guest/run.json')['image_sha256']==meta['cases']['runs/H2/'+case]['image_sha256']
            d=boot(hh,rr,cc)
            d['changes']=delta
            out['screens'][label+'/'+case]=d
        for arm,folder in [('H2',ref/'H2'),('compact',path/'s2-compact')]:
            h,r,_,c,_=decode(folder/case)
            hh,rr,_,cc,_=decode(folder/('m0-'+case))
            assert np.array_equal(c,cc)
            region=slice(121,420) if case=='flight' else slice(1184,1196)
            out['M0'][arm+'/'+case]=dict(ON=metrics(r[region]),OFF=metrics(rr[region]),
                wholeON=metrics(r[1:]),wholeOFF=metrics(rr[1:]),changes=differences(r,rr))
    for case,base in [('cross',path/'s2-base/cross'),('pressure-turn',ref/'small/turn')]:
        h,r,_,c,_=decode(base)
        hh,rr,_,cc,_=decode(path/'s2-compact'/case)
        assert np.array_equal(c,cc)
        out['stress'][case]=dict(H2=boot(h,r,c),compact=boot(hh,rr,cc),changes=differences(r,rr))
    for case in ['trace-turn','trace-flight','trace-lap']:
        def submitted(folder,name=case):
            h,r,_,c,b=decode(folder/name)
            n,lost=np.frombuffer(b,dtype='<u4',offset=h['offset'],count=2)
            assert not lost
            return c,np.frombuffer(b,dtype='<u4',offset=h['offset']+8,count=int(n)*6).reshape(-1,6),metrics(r[1:])
        c,d,a=submitted(ref/'H2')
        cc,dd,b=submitted(path/'s2-compact')
        assert np.array_equal(c,cc)
        out['traces'][case]=dict(H2=a,compact=b,submitted=len(d),same=np.array_equal(d,dd),
            controlHash=hashlib.sha256(d.tobytes()).hexdigest(),compactHash=hashlib.sha256(dd.tobytes()).hexdigest())
        if case!='trace-lap':
            for arm,folder,cam,entries in [('H2','s2-base',c,d),('compact','s2-compact',cc,dd)]:
                camera,off,_=submitted(path/folder,'m0-'+case)
                assert np.array_equal(camera,cam) and np.array_equal(entries[:,:2],off[:,:2])
                out['M0'][arm+'/'+case[6:]]['visible']=dict(sameOrderedMasks=True,submitted=len(entries),
                    changedWeights=int(np.any(entries[:,4:]!=off[:,4:],axis=1).sum()))
    for case in ('flight','turn','lap','cross','pressure-turn','recovery-cross','T2-1','T340-1'):
        film='fast' if case.startswith('T') else 'film'
        a=decode(path/('s2-base-'+film)/case)
        b=decode(path/('s2-compact-'+film)/case)
        assert np.array_equal(a[3],b[3])
        d=out['controls'][case]=dict(changes=differences(a[1],b[1]))
        normal='circuit-1' if case=='lap' else 'cross' if case=='recovery-cross' else case
        unobserved=decode(path/'s2-compact'/normal)
        assert np.array_equal(unobserved[3][:len(b[3])],b[3])
        d['instrumentationChanges']=differences(unobserved[1][:len(b[3])],b[1])
        d['lightMean']=float(np.mean([x['work']/MS for x in unobserved[1][1:len(b[3])]]))
        for label,(h,r,_,c,_) in [('H2',a),('compact',b)]:
            control=boot(h,r,c)
            control['readback']=quant([(x['read1']-x['read0'])/MS for x in r if x['read0']])
            control['release']=next((f for f in range(160,len(r)) if not r[f]['flags']),None)
            control['detail']=next((f for f in range(160,len(r)) if r[f]['tri0']),None)
            d[label]=control
    poses=set()
    for case in ('flight','turn'):
        poses.update(p.tobytes() for p in decode(ref/'H2'/case)[3])
    cross=decode(path/'s2-compact/cross')[3]
    out['heldOutUnique']=len(set(p.tobytes() for p in cross)-poses)
    save(w/'stage2/summary.json',out)

if __name__=='__main__':reduce(Path(sys.argv[1]).resolve())
