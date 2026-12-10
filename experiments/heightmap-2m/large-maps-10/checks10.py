"""Cross-run invariants and descriptive tail evidence. Use the complete raw checkout."""
from audit10 import *
from metrics7 import loadz
from statistics import median
def check_runs():
    manifest=load(R/'SOURCES.json')
    bench=load(N/'results/live/speed40-1_2_1_3/run.json')
    times=[];result={};preflight=[]
    for name,item in manifest['runs'].items():
        folder=R/name;info=load(folder/'run.json');app=info['application']
        for field in ('application','bios','cpu','gs'):assert info[field]==bench[field],(name,field)
        if name=='split/long40-off_2_1_3':
            assert info['speed']==dict(bench['speed'],vuThread='false')
            assert (folder/'profile.ini').read_bytes().replace(b'vuThread = false',b'vuThread = true')==(D.parent/'large-maps-4/benchmark-profile.ini').read_bytes()
        else:assert info['speed']==bench['speed'] and info['profile']==bench['profile']
        assert info['hostfs']==(item['config']!='disc')
        assert info['disc']==manifest['discs'][item['disc']]['sha256']
        if not (folder/'host.json').is_file():
            assert name.startswith(('pin-play/','pin-live/'))
            preflight.append(name)
            continue
        host=load(folder/'host.json')
        times.append((host['start'],host['finish'],name))
        result[name]=dict(seconds=info['wallSeconds'],samples=len(host['systemCpuPct']),
             mean=mean(host['systemCpuPct'])if host['systemCpuPct']else None,
             max=max(host['systemCpuPct'],default=None),logical=host['logical'])
    times.sort()
    for a,b in zip(times,times[1:]):assert a[1]<=b[0],(a,b)
    save(R/'schedule.json',dict(runs=len(times),cpu=result,order=[row[-1]for row in times],overlaps=0,
        preflightWithoutCpuSampling=preflight,
        seconds=sum(row[1]-row[0]for row in times)))
def check_arms(arm,speed):
    pol=2 if arm=='base'else 10
    parts=[0,1,2,3]if speed==40 else [0,3]
    rows={};result={}
    for k in parts:
        name=f"speed{speed}{'-1' if k==3 else ''}_{pol}_1_{k}"
        m,t,g=read(R/arm/name);rows[k]=g[m['prepare']:]
    for k in parts:
        g=rows[k];ref=rows[3]
        assert len(g)==len(ref)
        same={key:sum(np.array_equal(a[key],b[key])for a,b in zip(g,ref)) for key in
            'x z yaw pitch eye px pz h actualHeight tri active plan n'.split()}
        result[k]=dict(n=len(g),equal=same)
    return result
def characteristic(arm,names):
    groups={'all':[],'late':[],'warmLate':[]}
    attrs='service align drain terrainRelease modelRelease end interval io pack uv send modelSend'.split()
    if arm=='split':attrs+=['clear','request','finishWait']
    finite='n tri actors decor submitted materials inflight issued terrainBags objectBags busyAfter changed new reused rebuilt'.split()
    failures=[]
    for name in names:
        m,t,rows=read(R/arm/name)
        assert not m['check'] and not int(load(R/arm/name/'run.json')['config'].split()[-1])
        for r in rows:
            rec={k:r[k]/MS for k in attrs}|{k:r[k]for k in finite}
            rec.update(index=r['i'],read=int(r['busy']!=NONE),install=int(r['done']!=NONE),requestPage=int(r['start']!=NONE))
            if r['i']>=0:groups['all'].append(rec)
            if r['service']>GAME*MS:
                groups['late'if r['i']>=0 else 'warmLate'].append(rec)
                failures.append(dict(case=name,**rec))
        del rows
    out=dict(incidents=failures)
    for k,records in groups.items():
        data=dict(n=len(records))
        for field in [*attrs,*finite,'read','install','requestPage']:
            if not records:break
            values=[a[field]for a in records]
            data['nodes'if field=='n'else field]=dict(min=min(values),median=median(values),mean=mean(values),maximum=max(values))
        out[k]=data
    return out
def compare():
    controls={}
    for arm in ['base','live']:
        for speed in [20,40]:controls[arm+str(speed)]=check_arms(arm,speed)
    larger=[]
    for i in [1,2,3]:
        def route(arm,policy):
            m,t,g=read(R/arm/f'speed40-{i}_{policy}_1_3')
            return g[m['prepare']:]
        a,b,small=route('fullbase',2),route('fulllive',10),route('live',10)
        assert len(a)==len(b)==len(small)
        keys='x z eye yaw pitch h px pz actorY sample phase clip n tri active plan'.split()
        def matched(g,fields):
            return sum(all(np.array_equal(x[k],y[k])for k in fields)for x,y in zip(g,b))
        pair=matched(a,keys+['decor','submitted','kindMask','materials'])
        core=matched(small,keys)
        larger.append(dict(pair=i,frames=len(b),sameContent=pair,sameCore=core))
        assert pair==core==len(b)
    controls['larger']=larger
    save(R/'controls.json',controls)
    result={}
    for group in ['short','long','larger']:
        for name,x in load(R/(group+'.json')).items():
            arm=name[:-2]
            result[group+'-'+name]=characteristic(arm,x['runs'])
            print(group,name,result[group+'-'+name]['late']['n'],flush=True)
    for f in (R/'split').glob('*/summary.json'):
        result[f.parent.name]=characteristic('split',[f.parent.name])
    save(R/'tail-profile.json',result)
def validate():
    g=load(R/'placement.json')
    assert all(not x['all']['originMismatch']for key,x in g.items()if key.startswith(('live/','proof/')))
    for name,x in load(R/'support.json').items():
        if x.get('low'):
            # Route 4 deliberately exceeds both hardware control pitch limits.
            # Keep those failures in the data and compare them separately.
            assert not x['low']['clippedWithinPad'] and x['low']['minDepth']>.1,name
            if 'pressure_'not in name:assert not x['low']['outside'],name
        if 'visits'in x:
            assert not x['mismatches']and not x['visits'].get('disagree'),name
    coverage=load(R/'support.json')
    assert coverage['base/pressure_2_1_3']['low']['edge']==coverage['live/pressure_10_1_3']['low']['edge']
    assert coverage['base/pressure_2_1_3']['low']['fullyOutside']==coverage['live/pressure_10_1_3']['low']['fullyOutside']
    for name,x in load(R/'paired.json').items():
        if name.startswith('speed'):assert not any(x['play']['different'].values())
    for arm,pol in [('base',2),('live',10)]:
        for speed in [20,40]:
            for i in [1,2,3]:
                p=f'long{speed}-{i}_{pol}_1_3.json'
                a=load(R/'audit'/arm/p);x=load(R/'observer'/arm/p);d=a['drive']
                assert x['visitsAtInstallation']==d['total']['installed']
                assert not x['missSamples'] and x['500ms']['n']>=5
                assert d['total']['distinct']>51 and d['total']['peak']==51 and d['differentReread']>0
                assert a['maxGap']<=.25 and a['minClear']>=.1
    print('Checked contact, placement, short pairs, drive churn and sampled long coverage.')
if __name__=='__main__':
    for action in sys.argv[1:]:
        {'schedule':check_runs,'compare':compare,'validate':validate}[action]()
