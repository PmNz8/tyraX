"""Lossless GS stills and synchronized H.264 comparisons from the optical guests."""
from collections import defaultdict
from pathlib import Path
import sys,hashlib
from functools import lru_cache
from cost16 import POSE
import numpy as np
from PIL import Image
from matrix17 import WORK,RESULTS,read_json,save,plan,SCENERY,TRIPS,ready
from lab16 import read,sha,baseline
from pixels16 import frames,captures
from stats16 import companion
from media16 import same,encode
from motion12 import project
from support10 import sample
from quality7 import q
from bake17 import BAKE

OUT=WORK/'media17'
SIDE={'C16':'C16b','CX':'C16b','control17':'C16b','X17':'C17','C17':'C17','light17':'C17',
      'raw17':'albedo','local17':'local','sun17':'sun','flat17':'flat','returnC':'C16b','trace17':'C17'}
PREF={'shadow':150,'face':240,'edgeSun':180,'plane':210,'hollow':180,'rocky':360,'green':360,
      'ravine':180,'gully':210,'snow':210,'plain':300,'steppe':300,'shale':300,'crest':210,
      'home':228,'valley':204,'rock':468,'swivel':450,'bob':510}

def put(a,dest):
    plane=a[:,:,:3]
    dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():Image.fromarray(plane).save(dest,compress_level=7)
    assert np.array_equal(np.asarray(Image.open(dest)),plane)
    return dict(name=dest.relative_to(OUT).as_posix(),sha256=sha(dest),bytes=dest.stat().st_size,
                rgbHash=hashlib.sha256(plane.tobytes()).hexdigest())

REVISIT='revisit-film_10_1_3_1006'
REPHOTO='rephoto-film_10_1_3_1006'


def sources(arms,label):
    if label==REVISIT:
        label=REPHOTO
    data={}
    for arm in arms:
        p=RESULTS/arm/label
        if label==REPHOTO:
            old=read_json(RESULTS/arm/REVISIT/'run.json')
            new=read_json(p/'run.json')
            assert old['config']=='28 7168 1 1140 0 0 1 3 10 0'
            assert new['config']==old['config'][:-1]+'1006'
            assert all(old[k]==new[k] for k in ('disc','elf','profile','application','bios','speed','gs'))
        m,_,rows=read(p)
        side=companion(p,rows,True)
        ticks=captures(p,rows)
        pic=frames(arm,label)
        assert len(pic)==len(ticks) and pic.shape[1:]==(448,448,4)
        data[SIDE[arm]]=dict(arm=arm,images=pic,ticks=ticks,meta=m,rows=rows,
             towns=side['history'] if side else None,hash=hashlib.sha256(pic).hexdigest(),
             switches=side['switches'] if side else [])
    return data

@lru_cache(maxsize=1)
def replay():
    return q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)

def equivalent(a,b):
    if same(a,b):return True
    if not (all(a[k]==b[k] for k in POSE) and a['tri']==b['tri']
          and a['pressure']==b['pressure'] and a['kept']==b['kept']
          and np.array_equal(a['plan'],b['plan'])):return False
    # DVD completion order can permute active records. Admit such a pair
    # only if the tags with their phases agree and a second implementation
    # emits the identical capped four-coordinate stream in the same order.
    if sorted(a['active'].tolist())!=sorted(b['active'].tolist()):return False
    sim=replay()
    q.rebuild(sim,a,None)
    xyz=sim.output[:,:,:4].copy()
    q.rebuild(sim,b,None)
    return np.array_equal(xyz,sim.output[:,:,:4])

def matched(data,reordered=None):
    all_ticks=sorted(set.intersection(*(set(v['ticks']) for v in data.values())))
    base=data['C17']
    tables=list(data.values())
    lead=max(150,base['meta']['prepare'])
    yes=[];mismatches=[];panels=[]
    for k in all_ticks:
        if k<lead:continue
        if any(v['rows'][j]['screen']&1 for v in tables for j in (k-1,k)):
            panels.append(k);continue
        good=True;different=False
        for j in (k-1,k):
            a=base['rows'][j]
            for v in tables:
                r=v['rows'][j]
                if 'active' in a and 'active' in r:
                    ok=equivalent(a,r)
                    different|=ok and not np.array_equal(a['active'],r['active'])
                else:
                    # Sparse travel captures remain illustrations only.
                    ok=False
                if base['towns'] is not None and v['towns'] is not None:
                    ok=ok and base['towns'][j]==v['towns'][j]
                if not ok:good=False
        (yes if good else mismatches).append(k)
        if different and good and reordered is not None:reordered.append(k)
    return yes,mismatches,panels

def frame(data,key,k):
    obj=data[key]
    return obj['images'][obj['ticks'].index(k)]

def metadata(data,k):
    r=data['C17']['rows'][k]
    return {f:r[f] for f in ('k','x','z','eye','yaw','pitch','h','px','pz','actorY','heading','sample','phase','clip',
                              'n','tri','pressure','resident','submitted','decor','n0','n1','n2','moved') if f in r}

def report(label,data):
    permutations=[]
    ok,unmatched,panels=matched(data,permutations)
    return dict(label=REPHOTO if label==REVISIT else label,revision=2,verifiedPermutation=permutations,matched=ok,other=unmatched,excludedPanels=panels,
                sources={k:dict(arm=v['arm'],n=len(v['ticks']),sha256=v['hash']) for k,v in data.items()})

def brightness(a):
    return float(np.mean(a[:,:,:3]@np.array([.2126,.7152,.0722])))

def projected(sim,r,x,z):
    if 'active' not in r:return None
    q.rebuild(sim,r,None)
    try:height=float(sample(sim.draw,x,z)[0])
    except AssertionError:return None
    u,v,d=project(r,x,z,height)
    if d<3:return None
    i,j=int(round(224+u)),int(round(224-v))
    if not (8<i<440 and 8<j<440) or (abs(i-224)<25 and 198<=j<=428) or (abs(i-224)<135 and 215<=j<=328):return None
    # Check obstruction along the sight line against the rebuilt terrain.
    t=np.linspace(.01,.98,160)
    try:
        floors=sample(sim.draw,r['x']+(x-r['x'])*t,r['z']+(z-r['z'])*t)
    except AssertionError:return None
    margin=float((r['eye']+(height-r['eye'])*t-floors).min())
    if margin<-.03:return None
    return dict(col=i,row=j,emittedHeight=height,depth=float(d),rayClearance=margin)

def probe(sim,data,name,ticks):
    # The target is a fixed physical location declared in routes17.json.
    # Choose the closest clear, matched time to the intended composition.
    point=read_json(BAKE/'light-proof.json')['sample']['sites'][name]
    x,z=point['x'],point['z']
    r=data['C17']['rows']
    for k in sorted(ticks,key=lambda step:abs(PREF[name]-step)):
        at=[projected(sim,r[i],x,z) for i in (k-1,k)]
        if None in at:continue
        p=at[1]
        i,j=p['col'],p['row']
        values={}
        for key in data:
            image=frame(data,key,k)[j-4:j+5,i-4:i+5,:3]
            values[key]=dict(meanRGB=image.mean(axis=(0,1)).tolist(),luma=brightness(image))
        if 'albedo' in values:
            diff=np.ptp(np.stack([frame(data,a,k)[j-4:j+5,i-4:i+5,:3] for a in ('albedo','local','sun','C17')]),axis=0)
            changed=np.max(diff,axis=2)>1
            if not changed[4,4] or changed.sum()<77:continue
        return k,dict(reference=point,projection=p,preceding=at[0],sampleSide=9,region=values)
    return min(ticks,key=lambda step:abs(PREF[name]-step)),dict(reference=point,projection=None)

def stills(arms,label,sim):
    name=label.split('-')[0]
    target=RESULTS/'visual17'/'stills'/(name+'.json')
    if target.is_file() and read_json(target).get('revision')==2:return read_json(target)
    data=sources(arms,label)
    info=report(label,data)
    ticks=info['matched']
    assert ticks,(name,'no matching frames')
    if name in {s['name'] for s in TRIPS}:
        k,info['probe']=probe(sim,data,name,ticks)
    else:k=min(ticks,key=lambda x:abs(x-PREF[name]))
    info['frame']=metadata(data,k)
    info['pictures']={}
    for key in data:
        info['pictures'][key]=put(frame(data,key,k),OUT/'kadry'/name/f'{k:04}-{key}.png')
    if 'sun' in data:
        def color(key):return frame(data,key,k)[:,:,:3].astype(float)
        # Zeros include sky and actors. Use a union across all ablations,
        # without selecting the mask separately for the step being measured.
        variants=['albedo','local','sun','C17']
        imagery=np.stack([color(key) for key in variants])
        mask=(np.ptp(imagery,axis=0)>1).any(axis=2)
        assert mask.any()
        luma=(imagery@np.array([.2126,.7152,.0722]))[:,mask]
        info['affectedPixels']=int(mask.sum())
        info['effects']={}
        for key,j in [('local',1),('cast',2),('sky',3)]:
            v=luma[j]-luma[j-1]
            info['effects'][key]=dict(mean=float(v.mean()),p05=float(np.percentile(v,5)),
                p95=float(np.percentile(v,95)),darker4=int((v<=-4).sum()),brighter4=int((v>=4).sum()))
    save(target,info)
    print('Still',name,k,len(ticks),info.get('probe',{}).get('projection'),flush=True)
    return info

def film(arms,label):
    name=label.split('-')[0]
    target=RESULTS/'visual17'/'films'/(name+'.json')
    if target.is_file():return read_json(target)
    data=sources(arms,label)
    info=report(label,data)
    step=data['C17']['ticks'][1]-data['C17']['ticks'][0]
    assert data['C16b']['ticks']==data['C17']['ticks']
    ids=data['C17']['ticks']
    spans=[]
    for k in info['matched']:
        if not spans or k!=spans[-1][-1]+step:spans.append([])
        spans[-1].append(k)
    assert spans,('no matched sequence',name)
    seq=max(spans,key=len)
    lo=ids.index(seq[0]);hi=ids.index(seq[-1])+1
    assert len(seq)>=10,(name,len(seq))
    path=OUT/'filmy'/(name+'.mp4')
    info['movie']=encode([data[key]['images'] for key in ('C16b','C17')],lo,hi,step,path)
    info.update(path=path.relative_to(OUT).as_posix(),start=seq[0],end=seq[-1],stride=step,
                actualFrames=len(seq),duration=len(seq)*step*1001/60000)
    info['transitions']=[list(map(int,t)) for t in data['C17']['switches'] if seq[0]<=t[0]<=seq[-1]]
    info['pictures']=[]
    for percent in (0,.25,.5,.75,.98):
        k=seq[int((len(seq)-1)*percent)]
        pair={key:put(frame(data,key,k),OUT/'kadry'/name/f'{k:04}-{key}.png') for key in data}
        info['pictures'].append(dict(frame=metadata(data,k),images=pair))
    save(target,info)
    print('Film',name,seq[0],seq[-1],len(seq),'matched of',len(ids),'switches',len(info['transitions']),flush=True)
    return info

def collect(groups,strict):
    sim=q.host(baseline.base.lab.SRC,baseline.base.lab.HOST)
    jobs=defaultdict(list)
    for g,a,l in plan(groups):
        if g=='trace' and l.startswith('long'):continue
        jobs[(g,l)].append(a)
    for (g,l),arms in jobs.items():
        if not all(ready(a,REPHOTO if l==REVISIT else l) for a in arms):
            if strict:raise FileNotFoundError((g,arms,l))
            continue
        if g=='stills':stills(arms,l,sim)
        else:film(arms,l)
if __name__=='__main__':
    groups=[g for g in sys.argv[1:] if not g.startswith('--')]
    collect(groups or ['stills','film','flyby','trace'],'--partial' not in sys.argv)
