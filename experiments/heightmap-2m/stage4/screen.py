"""Gate A. Preserve output and scheduling checks independently of operation counters."""
from s4lab import *
import visual
import hashlib

OUTPUT=set('cut triangles packages records flags sent returns ready first maxReturn'.split())
OUTPUT.update(f'{k}{i}' for k in ('tri','drawn') for i in range(7))
def compare(a,b):
    assert len(a)==len(b)
    work=differences(a,b)
    delta={}
    for k in sorted(OUTPUT):
        changed=[i for i,(l,r) in enumerate(zip(a,b)) if l[k]!=r[k]]
        if changed:delta[k]=dict(count=len(changed),first=changed[:8])
    return dict(output=delta,internal={k:v for k,v in work.items() if k not in OUTPUT})

def pixels(a,b):
    cam,r,p,images=visual.frames(a)
    cc,rr,q,shots=visual.frames(b)
    assert np.array_equal(cam,cc) and p.keys()==q.keys() and images.keys()==shots.keys()
    return dict(records=len(p),changedRecords=[k for k in p if not np.array_equal(p[k],q[k])],
        pixels={str(k):int(np.any(images[k]!=shots[k],axis=2).sum()) for k in images},
        hashes={str(k):hashlib.sha256(shots[k].tobytes()).hexdigest() for k in shots},**compare(r,rr))

def short_run(data,control,case):
    h,r,m,c,_=data
    assert np.array_equal(control[3],c)
    first=next(i for i,row in enumerate(r) if not row['flags'])
    result=dict(stats=metrics(r[1:]),heap=h['maxHeap'],start=event(r,first),
                **compare(control[1],r))
    x,y={'flight':(121,420),'turn':(1184,1196),'pivot':(600,631)}[case]
    result['window']=metrics(r[x:y])
    result['event']=event(r,{'turn':1188,'pivot':600,'flight':first}[case])
    if case=='pivot':result['returns']=pivots(r,c)
    return result

def screen(w,options):
    setup(w)
    data={'controls':{},'options':{}}
    source=archive3(w)
    info=read(S3/'results/manifest.json')
    compact=read(S3/'results/primary.json')['main']['Compact']
    control={k:decode(source/k) for k in SHORT}
    for case in SHORT:
        ref=control[case]
        x=data['controls'][case]=[]
        for folder in [source,*[runs(w,'ref'+str(j)) for j in (1,2,3)]]:
            p=folder/case
            if folder!=source and (p/'guest/settings.ini').exists():assert profile(p)==info['profile']
            assert read(p/'guest/run.json')['image_sha256']==info['cases'][REF+'/'+case]['iso']
            item=short_run(decode(p),ref,case)
            assert not item['output'] and not item['internal']
            x.append(item)
    for tag in ['ref1',*options]:
        path=w/'stage4/original/stage3'/WIN if tag=='ref1' else build_path(w,tag)
        elf=path/'build/H2.elf'
        if elf.exists():
            load,digest=load_size(elf),sha(elf)
        else:
            receipt=read(path/'build/image.json')
            load,digest=receipt['load'],receipt['elf']
        static=sum(stat(path/'build').values())
        # Use the same image anchor as Stage 3 even for the short baselines.
        image=max(0,load-compact['load']-(static-sum(compact['symbols'].values())))
        entry=data['options'][tag]=dict(elf=digest,load=load,static=static,imageCharge=image,cases={},quality={})
        for case in SHORT:
            folder=runs(w,tag)
            d=decode(folder/case)
            zero=decode(folder/('zero-'+case))
            result=entry['cases'][case]=short_run(d,control[case],case)
            v=result['memory']=paired(static,d,zero)
            v['process']=process(load,d)
            v['empty']=process(load,zero)
            ref=data['options']['ref1']['cases'][case]['memory']
            v['common']=max(0,v['empty']['floor']-ref['empty']['floor'])
            v['charged']=v['envelope']+image+v['common']
            v['limit']=ref['charged']*105//100
            v['passed']=v['charged']<=v['limit']
            print(tag,case,*[round(x,5) for x in list(result['stats']['times']['work'].values())[:-1]],
                  'window',round(result['window']['times']['work']['mean'],5),
                  'event',round(result['event']['work'],5),'RAM',v['charged'],v['limit'],result['output'],result['internal'])
        if tag!='ref1':
            for case in ('central','legacy'):
                q=entry['quality'][case]=pixels(source/case,runs(w,tag)/case)
                print(tag,case,q['records'],len(q['changedRecords']),sum(q['pixels'].values()),q['output'])
    if 'links_bounds_idle' in options:
        for tag in ('ref1','links_bounds','links_bounds_idle'):
            folder=runs(w,tag)
            d,zero=[decode(folder/k) for k in ('lap','zero-lap')]
            if tag=='ref1':original=d
            assert np.array_equal(d[3],original[3])
            rows=d[1]
            e=data['options'][tag]
            v=paired(e['static'],d,zero)
            v.update(process=process(e['load'],d),empty=process(e['load'],zero))
            entry=e['lap']=dict(memory=v,sections={},**compare(original[1],rows))
            ref=data['options']['ref1']['lap']['memory']
            v['common']=max(0,v['empty']['floor']-ref['empty']['floor'])
            v['charged']=v['envelope']+e['imageCharge']+v['common']
            v['limit']=ref['charged']*105//100
            v['passed']=v['charged']<=v['limit']
            for a,b in [(1,3660),(600,631),(631,840),(840,1320),(1320,3660)]:
                delta=max(((rows[i]['work']-original[1][i]['work'])/MS,i) for i in range(a,b))
                entry['sections'][f'{a}-{b}']=dict(peakDelta=delta,stats=metrics(rows[a:b]))
            print(tag,'lap',v['charged'],v['limit'],entry['output'],entry['sections']['1-3660']['peakDelta'])
    save(w/'stage4/screen.json',data)
    return data
if __name__=='__main__':screen(Path(sys.argv[1]).resolve(),sys.argv[2:])
