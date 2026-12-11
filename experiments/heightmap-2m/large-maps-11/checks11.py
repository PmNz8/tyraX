"""Independent checks across entry, continuous flight, cache churn, first exposure and safety."""
from lab11 import *
from entry11 import holds
from metrics7 import loadz
from collections import Counter
def timeline():
    traces={}
    for path in sorted((R/'audit').glob('*/*.json')):
        arm,name=path.parent.name,path.stem
        a=load(path)
        if a['mode']!='timed':continue
        m,tail,allrows=read(R/arm/name);rows=allrows[m['prepare']:]
        hidden=[r for r in rows if r['screen']&1]
        if m['prepare']and m['route']!=21:assert not hidden,(arm,name)
        for r in allrows:
            if r['late']:assert r['done']==NONE
            if r['moved']:assert not r['reason'] and not r['screen']&4
        blocks=holds(rows)
        assert sum(t['requests']for t in blocks)==a['play']['holds']
        assert a['maxGap']<=.25 and a['minClear']>=.1,(arm,name,a['maxGap'],a['minClear'])
        case=arm+'/'+name
        x=dict(holds=blocks,preparationHolds=holds(allrows[:m['prepare']]),panels=len(hidden),
             maxContactError=a['maxGap'],minClear=a['minClear'],minEyeToCut=a['eyeFloor'],
             n=len(rows),maxTerrain=max(r['tri']for r in allrows),animated=a['play']['anim'],
             stale=sum(r['late']for r in allrows),installed=sum(r['done']!=NONE for r in allrows),
             clipCounts=dict(Counter(r['clip']for r in rows)),peakObjects=max(r['submitted']for r in rows))
        if m['route']in (17,18):
            o=load(R/'observer'/arm/(name+'.json'));drive=a['drive']
            assert o['visitsAtInstallation']==drive['total']['installed']==x['installed']
            assert drive['total']['distinct']>51 and drive['total']['peak']==51 and drive['differentReread']>0
            assert not o['missSamples']and o['500ms']['n']>=5 and a['play']['anim']==len(rows)
            assert abs(a['play']['moved']-6464)<1e-4 and not drive['pending']
            x.update(observed=o['observed'],returns=drive['differentReread'],drive=drive['total'])
        if name.startswith('pad_'):
            x['pilot']=dict(ground=sum(r['h']==2 for r in rows),
               independent=sum(abs(r['heading']-r['yaw'])>1 and r['moved']>0 for r in rows),
               stopped=sum(r['asked']==0 for r in rows),
               reversing=sum(r['vx']<0 for r in rows),
               near=min((r['nearest']for r in rows if r['submitted']),default=None),
               commanded=sorted(set(round(math.hypot(r['vx'],r['vz']),3) for r in rows)))
            assert x['pilot']['commanded']==[0,4,20,40] and x['pilot']['independent'] and x['pilot']['reversing']
        traces[case]=x
    save(R/'motion.json',traces)
    print('timed traces',len(traces),flush=True)
def coverage():
    output={}
    for f in sorted((R/'observer').glob('*/*.json')):
        arm,name=f.parent.name,f.stem
        obs=load(f)
        assert obs['maxY']<=.0001 and obs['maxSeam']<=.001 and not obs['unmatched']and not obs['survivors']
        if obs['kind']=='dense':assert obs['controlled']==obs['observed']
        if arm=='live' and name.startswith(('flight_','diagonal_','reserve_','pivot_','mix_','pad_','speed20','speed40')):
            assert obs['geometric']['passed']==obs['controlled'],name
        output[arm+'/'+name]=dict(scope=obs['kind'],n=obs['observed'],total=obs['controlled'],
              witnesses=obs['witnessFrames'],native=obs['nativeTriangles'],y=obs['maxY'],seam=obs['maxSeam'],
              geometry=obs['geometric']['passed'],phase=obs['credit']['passed'])
    common={}
    for f in sorted((R/'common').glob('*/*.json.gz')):
        data=loadz(f)
        def count(g):
            return dict(n=len(g),geometry=sum(r['passed']for r in g),phase=sum(r['phaseOK']for r in g),
                 minPercent=min((r['geometry'] for r in g),default=None))
        common[f.name.split('.')[0]]=dict(all=count(data),shown=count([r for r in data if not r['screen']&1]),
              controlled=count([r for r in data if r['step']>=0]))
    entry={}
    for f in sorted((R/'entry/live').glob('*.json')):
        for w in load(f)['windows']:
            if not w['shown']['n']:
                assert w['firstWorld'] is None and w['accepted'] is None
                continue
            assert w['shown']['n']==w['shown']['geometric']
            assert w['firstContact']['k']<=w['firstWorld']['k']<w['enabled']['k']
            entry[f.stem+'/'+str(w['first']['i'])]=dict(world=w['firstWorld']['i'],n=w['shown']['n'])
    save(R/'coverage.json',dict(terrain=output,commonCamera=common,opened=entry))
    print('observers',len(output),'common',len(common),'opened',len(entry),flush=True)
def support():
    placement={}
    for f in sorted((R/'placement').glob('*/*.json')):
        arm,name=f.parent.name,f.stem
        x=load(f);g=x['visible'];low=x.get('low')
        assert not x['driftMismatch'] and not x['selectionErrors'],(arm,name,x['selectionErrors'][:8])
        if x['fixed']:
            assert not (g['span'] or g['travel'] or g['net'] or x['guestFloorProblems'] or x['exposedPoints']),(arm,name)
            if low:
                assert not low['clippedWithinPad'] and low['minDepth']>.1,(arm,name)
                if not name.startswith('pressure'):assert not low['outside'],(arm,name)
        placement[arm+'/'+name]=dict(fixed=x['fixed'],frames=x['frames'],cuts=x['withCut'],first=x['firstExposed'],
            returns=x['reentries'],floorPoints=x['footprintSamples'],exposed=x['exposedPoints'],
            adjacent=g['adjacent']['peak'],span=g['span'],travel=g['travel'],net=g['net'],
            onReturn=g['returnsOrGaps']['peak'],centre=g['maxError'],close=g['closeError'],
            bottom=g['bottomWorst'],deepest=g['deepest'],low=low)
    pairs={}
    for a,b in [('base','live'),('more','full'),('script','live')]:
        for key,x in placement.items():
            if not key.startswith(a+'/'):continue
            name=key.split('/')[1];y=placement.get(b+'/'+name)
            if y is None:continue
            u,v=x['first'],y['first']
            pairs[a+'-'+b+'/'+name]=dict(onlyA=sorted(set(u)-set(v)),onlyB=sorted(set(v)-set(u)),
                firstChange={k:v[k]-u[k] for k in sorted(u.keys()&v.keys())if u[k]!=v[k]})
    save(R/'support.json',dict(placement=placement,firstExposure=pairs))
    print('placement',len(placement),'paired',len(pairs),flush=True)
def camera():
    from contact10 import placed
    from pose9 import projection
    src=Path(os.environ['H9_MEDIA'])/'scene.bin'
    assert sha(src)==load(R/'pin.json')['scene']
    points=np.fromfile(src,'<f4',90*287*3,offset=64+524288).reshape(90,287,3).astype('f8')
    results={}
    for path in sorted((R/'placement').glob('*/*.json')):
        arm,name=path.parent.name,path.stem
        m,_,rows=read(R/arm/name)
        if not rows[0]['actors']:continue
        air=projection(rows,points)
        if not m['check']:air.pop('maxDepthError')
        body=placed(rows)
        clips=[r['i']for r in rows if r['h']>=5 and not r['screen']&1]
        visible=set(clips)
        crop=[i for i,_,_ in air['edgeFrames']if i in visible]
        sample=dict(air=air,visibleAir=len(clips),visibleAirCrop=crop,body=body,
            minEyeShown=min(r['eye']-r['visible']for r in rows if not r['screen']&1))
        if m['check']:
            world=[r for r in rows if not r['screen']&1]
            sample.update(poses=len(set(r['pose']for r in rows)),peakDrift=max(r['drift']for r in rows),
                minDepth=min(r['minDepth']for r in world),floorResidual=max((abs(r['clearance'])for r in world if r['h']==2),default=None),
                lowResidual=min(r['clearance']for r in world),visibleBaseError=max(r['baseError']for r in world))
        results[arm+'/'+name]=sample
        assert not body['originMismatch'] and sample['minEyeShown']>=.1,(arm,name,body)
        if arm in ('live','proof','full'):assert not crop,(arm,name,crop[:5])
    save(R/'camera.json',results)
    print('camera paths',len(results))
def media():
    manifest=load(R/'gs.json')
    assert len(manifest['captures'])==16 and len(manifest['comparisons'])==8
    for v in manifest['captures'].values():
        assert int(v['probe']['nb_frames'])==(v['last']-v['first'])//v['stride']+1
        assert v['probe']['codec_type']=='video'
    ids=load(R/'pixels.json')
    for test in ids.values():
        for site in test['selected']['sites'].values():
            assert not (site['adjacent']or site['returnPeak']or site['travel']or site['span'])
    assert load(R/'memory.json')['process']<=6340608
    for arm in ['original','play']:
        boot=R/arm/'disc'
        assert not load(boot/'run.json')['hostfs']and 'play frame=900'in (boot/'guest.txt').read_text()
    print('verified capture index, site heights, release memory and standalone boot receipts')
if __name__=='__main__':
    steps=dict(timeline=timeline,coverage=coverage,support=support,camera=camera,media=media)
    for k in sys.argv[1:]or steps:steps[k]()
