"""Isolate the contribution of distance fog on the existing market and valley views."""
from pathlib import Path
import hashlib
import shutil
import sys
import numpy as np
from build17 import HERE, WORK, RESULTS, build, metadata, read_json, save, sha
from seal17 import signature
from release17 import parameters
from matrix17 import plan, ready, run17

ARM = 'air17'
STILLS = ('home','valley')


def schedule():
    return [l for g,a,l in plan(('depth','stills')) if a=='X17' and
            ((g=='depth' and l.startswith('far')) or (g=='stills' and l.split('-')[0] in STILLS))]


def identity(work):
    release = read_json(HERE/'results/release.json')
    reference = release['programs']['X17']
    obj = work/'build'/ARM
    b = read_json(work/'results'/ARM/'build.json')
    units = {f:sha(obj/'src'/f) for f in b['source']}
    assert units == b['source'] and b['haze17']==0
    assert b['input']==reference['input'] and b['material17']==reference['texture']==sha(obj/'material.bin')
    assert b['elf']==sha(work/'builds'/ARM/'H6.elf')
    h = (obj/'src/config.hpp').read_bytes()
    assert h.count(b'#define H17_HAZE 0\n')==1
    original = h.replace(b'#define H17_HAZE 0\n',b'#define H17_HAZE 1\n')
    units['config.hpp'] = hashlib.sha256(original).hexdigest()
    assert signature(units)==reference['source']
    assert sha(work/'candidate.iso')==release['discs']['candidate']['sha256']
    return dict(arm=ARM,elf=b['elf'],restoredSource=signature(units),
                input=b['input'],texture=b['material17'],schedule=schedule())


def prepare(prior):
    release = read_json(HERE/'results/release.json')
    assert read_json(prior/'results/regenerated17.json')==release
    metadata()
    for f in ('candidate.iso','candidate.json'):
        if not (WORK/f).exists():
            shutil.copyfile(prior/f,WORK/f)
    if not (WORK/'builds'/ARM/'build.json').is_file():
        args = list(parameters('X17'))
        args[0],args[4] = ARM,'0'
        build(*args)
    stamp = identity(WORK)
    assert len(stamp['schedule'])==13
    save(RESULTS/'tables/air17-source.json',stamp)
    print('Restored',stamp['restoredSource'],len(stamp['schedule']))


def acquire():
    assert identity(WORK)==read_json(RESULTS/'tables/air17-source.json')
    for label in schedule():
        if (WORK/'hold17').is_file():
            raise SystemExit('Paused before '+label)
        if not ready(ARM,label):
            run17.job('candidate',ARM,label)
        assert ready(ARM,label)


def measure(work):
    # This step runs in the main environment. Re-read all regular GS images
    # from that root, plus the single diagnostic stream from the probe root.
    import paths16, stats16
    from cost17 import read, companion, OUT
    from pixels16 import captures, world_for
    from visual17 import sources, frame, SIDE, matched, put, OUT as media
    from visibility17 import identity as markers
    from skyline17 import digest, outline, stats, WEIGHTS, surroundings, relative
    from supplement17 import authenticate

    stamp = identity(work)
    assert stamp == read_json(work/'results/tables/air17-source.json')
    jobs = [(ARM,label,'candidate') for label in schedule()]
    auth = authenticate(work,jobs,{ARM:stamp['elf']})
    assert auth['count']==13
    old = read_json(OUT/'skyline17.json')
    catalogue = sha(world_for('X17'))
    assert catalogue==sha(world_for('idC'))
    group, = [g for g in read_json(world_for('idC'))['groups'] if g['name']=='Bell market']
    results = {}
    SIDE.update(idC='oldID', id17='newID')
    for _,label,_ in jobs:
        name = label.split('-')[0]
        market = name.startswith('far')
        data = sources(['CX','X17']+(['idC','id17'] if market else []),label)
        report = (read_json(RESULTS/'visibility17/id17'/(name+'.json'))['scene'] if market
                  else read_json(RESULTS/'visual17/stills'/(name+'.json')))
        k = report['frame']['k']
        path = work/'results'/ARM/label
        m,_,rows = read(path)
        ticks = captures(path,rows)
        pic = np.memmap(work/'runs'/ARM/label/'elf/H6.gs',mode='r',dtype='u1').reshape(-1,448,448,4)
        assert len(pic)==len(ticks)
        # Resolve the original reader's catalogue and model costs against
        # the diagnostic root without staging any of its files in the main run.
        saved = paths16.RESULTS, stats16.RESULTS
        try:
            paths16.RESULTS = stats16.RESULTS = path.parent.parent
            assert sha(world_for(ARM))==catalogue
            assert sha(paths16.RESULTS/'models.json')==sha(RESULTS/'models.json')
            history = companion(path,rows,True)['history']
        finally:
            paths16.RESULTS, stats16.RESULTS = saved
        data['clear'] = dict(rows=rows, meta=m, towns=history,
                             images=pic, ticks=ticks)
        same,other,panels = matched(data)
        assert k in same,(name,k,same)
        rgb = {s:frame(data,s,k)[:,:,:3] for s in ('C16b','C17','clear')}
        for s in ('C16b','C17'):
            assert digest(rgb[s])==report['pictures'][s]['rgbHash']
        picture = put(rgb['clear'],media/'kadry/air'/(name+'.png'))
        change = np.abs(rgb['clear'].astype(float)-rgb['C17'])
        evidence = dict(k=k, same=len(same), other=len(other), panel=len(panels),
                        photo=picture, frames=digest(pic), changed=int(np.any(change,axis=2).sum()),
                        meanRGB=float(change.mean()))
        if market:
            initial = old[name]
            ids = markers((data,'oldID'), k)
            assert np.array_equal(ids,markers((data,'newID'), k))
            mask = (ids>group['first']) & (ids<=group['first']+group['count'])
            assert digest(mask)==initial['mask']
            y,x,v,u = outline(ids,mask)
            assert len(y)==initial['edges']
            if len(y):
                neighbours = surroundings(ids,mask)
                edges = {}
                for s,img in rgb.items():
                    val = (img[y,x].astype(float)-img[v,u].astype(float))@WEIGHTS
                    edges[s]=stats(val)
                    edges[s]['context']=relative(img,neighbours,val)
                    if s!='clear':
                        assert edges[s]==initial[s]
                evidence['contrast']=edges
                evidence['marketPixels']=int(mask.sum())
                evidence['buildingDifference']={}
                for arm in ('C16b','C17'):
                    # Use ID pixels for location only. Read both colours from
                    # the ordinary passes. Retain one-code changes explicitly.
                    diff=np.abs(rgb[arm][mask].astype('i2')-rgb['clear'][mask]).max(axis=1)
                    evidence['buildingDifference'][arm]=dict(changed=int((diff>0).sum()),
                            overOne=int((diff>1).sum()),maximum=int(diff.max()))
                evidence['changedAgainstC16b']=evidence['buildingDifference']['C16b']['changed']
                print(name,len(y),evidence['changedAgainstC16b'],
                      *(round(edges[s]['mean'],2) for s in ('C16b','clear','C17')),flush=True)
        results[name] = evidence
    save(OUT/'air17.json',dict(program=stamp,jobs=auth,scenes=results))
    print('Matched exposures',len(results),'paired with the frozen final captures')


if __name__=='__main__':
    root = Path(sys.argv[1]).resolve()
    assert root!=WORK.resolve()
    for task in sys.argv[2:]:
        if task=='measure':
            assert root.name=='focus17'
            measure(root)
        elif task in ('prepare','acquire'):
            assert WORK.name=='focus17'
            if task=='prepare':
                prepare(root)
            else:
                acquire()
        else:
            raise ValueError(task)
