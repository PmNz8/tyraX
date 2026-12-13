"""Independent product check. Only path-free identities belong in the repository."""
from paths18 import *
import release18 as rel

SOURCE='01d49a63b330b360cd8cad8d6468e99792ceb06c'
REFERENCE=HERE/'results/products18.json'

def media():
    iso=WORK/'candidate.iso'
    manifest=doc(iso.with_suffix('.json'))
    assert entry(iso)=={k:manifest[k]for k in ('sha256','bytes')}
    extents=manifest['files']
    assert set(extents)=={'TYRAX.ELF','SYSTEM.CNF','PAGES.BIN','META/PAGES.SHA'}
    with iso.open('rb') as f:
        last=0
        for record in sorted(extents.values(),key=lambda z:z['lba']):
            start=record['lba']*2048
            assert last<=start and 0<record['bytes']<=manifest['bytes']-start
            f.seek(start)
            h=hashlib.sha256()
            left=record['bytes']
            while left:
                data=f.read(min(1<<20,left))
                if not data:raise EOFError
                h.update(data)
                left-=len(data)
            assert h.hexdigest()==record['sha256']
            last=f.tell()
    for k,path in [('TYRAX.ELF',WORK/'builds/play18/H6.elf'),('PAGES.BIN',DATA/rel.WORLD/'pages64.bin')]:
        assert extents[k]==dict(entry(path),lba=extents[k]['lba'])
    return manifest

def translation(arm):
    folder=WORK/'build'/arm
    out=WORK/'builds'/arm
    b=doc(out/'build.json')
    assert b['baseline18']==PIN and b['revision']==SOURCE,arm
    assert b['settings18']['MODE'] in (0,int(rel.MODE))
    assert b['input']==sha(folder/'input.bin')==sha(folder/'src/ee/replay.bin')
    assert b['material17']==sha(folder/'material.bin')
    assert b['elf']==sha(out/'H6.elf')
    units={k:sha(folder/'src'/k)for k in b['source']}
    assert units==b['source'] and sha(folder/'src/h5.cpp')==units['game.cpp']
    for k,v in units.items():
        if (HERE/k).is_file() and k.endswith(('.hpp','.inc')):assert sha(HERE/k)==v
    if b['settings18']['MODE']:
        assert b['world18']==rel.WORLD and b['atlas18']==rel.ART
        assert b['pages18']==doc(DATA/rel.WORLD/'author18.json')['outputs']['pages64.bin']
        assert b['library18']==entry(folder/'library.bin')
        assert b['peaks18']==entry(folder/'peaks.bin')==entry(DATA/rel.ART/'peaks.bin')
    if arm=='play18':assert b['queued17'] and b['parent18']=='play17'
    return dict(elf=entry(out/'H6.elf'),parent=b['parent18'],units=len(units),source=signature(units),
        input=b['input'],texture=b['material17'],library=b['library'],compiler=b['compiler'],
        sdk=signature(b['sdk']),layout=doc(out/'map.json')['sizes'],cover=b.get('library18'),
        peaks=b.get('peaks18'),settings=b['settings18'])

def products():
    world=DATA/rel.WORLD
    art=DATA/rel.ART
    compiler=doc(world/'author18.json')
    assert {k:entry(HERE/k) for k in compiler['source']}==compiler['source']
    pack={k:entry(world/k) for k in compiler['outputs']}
    assert pack==compiler['outputs']
    for k in ('herbs.bin','herbs.bin.index','verify.json','clear-'+rel.ART+'.json'):
        pack[k]=entry(world/'audit'/k)
    resources=doc(art/'library.json')
    assert {k:entry(MODELS/k) for k in resources['input']}==resources['input']
    for k in ('library','peaks'):
        pack[k]=entry(art/(k+'.bin'))
        assert pack[k]==doc(art/(k+'.json'))['content']
    pack.update(requiredModels=signature(resources['input']),models=len(resources['input']),
                rawLibrary=signature(resources),summits=signature(doc(art/'peaks.json')))
    programs={a:translation(a) for a in sorted([*rel.TARGETS,'rimC','rim18','cost18'])}
    controls={}
    for a in rel.BASELINES:
        elf=WORK/'builds'/a/'H6.elf'
        assert sha(elf)==doc(elf.with_name('build.json'))['elf']==sha(PARENT/'final/builds'/a/'H6.elf')
        controls[a]=entry(elf)
    controls.update(queued=entry(PARENT/'playq/final/builds/play17/H6.elf'),
                    queuedImage=entry(PARENT/'playq/final/candidate.iso'))
    cases={k:entry(RESULTS/(k+'.json'))for k in ('campaign18','rim18','profile18')}
    return dict(source=SOURCE,parent=PIN,world=pack,programs=programs,controls=controls,cases=cases,dvd=media())

def seal(init=False):
    if not __debug__:raise ValueError('Run without -O')
    actual=products()
    save(RESULTS/'rebuilt18.json',actual)
    if init:
        if REFERENCE.exists():raise FileExistsError(REFERENCE)
        save(REFERENCE,actual)
    expected=doc(REFERENCE)
    if expected!=actual:
        for k,r in expected.items():
            if actual.get(k)==r:continue
            print('Different',k,[n for n in r if r[n]!=actual[k].get(n)] if isinstance(r,dict)else r)
        raise ValueError('Release check failed')
    result=dict(source=SOURCE,sha256=sha(REFERENCE),programs=len(actual['programs']),
        units=sum(r['units'] for r in actual['programs'].values()),disc=actual['dvd']['sha256'],
        play=actual['programs']['play18']['elf'],sites=actual['world']['sites.bin']['sha256'])
    save(RESULTS/'seal18.json',result)
    print('Release verified',result,flush=True)
if __name__=='__main__':seal(sys.argv[1:]==['--init'])
