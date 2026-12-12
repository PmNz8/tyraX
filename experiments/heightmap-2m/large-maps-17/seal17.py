"""Re-hash every generated translation unit, data file and optical extent."""
import json,hashlib,sys
from pathlib import Path
from build17 import HERE,CONFIG,WORK,BASE,RESULTS,BAKE,sha,read_json,save
from release17 import PROGRAMS,IMAGES,parameters
from bake17 import MASTER,ORIGINAL

SOURCE='1d24255e7f82df1e48b9e1964769c2142c3e33ed'

def signature(o):
    return hashlib.sha256(json.dumps(o,separators=(',',':'),sort_keys=True).encode()).hexdigest()

def reader(p):
    return dict(bytes=p.stat().st_size,sha256=sha(p))

def iso(name,arm):
    path=WORK/(name+'.iso')
    table=read_json(path.with_suffix('.json'))
    assert reader(path)=={k:table[k] for k in ('bytes','sha256')}
    assert table['files']['TYRAX.ELF']['sha256']==sha(WORK/'builds'/arm/'H6.elf')
    mode=read_json(RESULTS/arm/'build.json')['bake17']
    assert table['files']['PAGES.BIN']['sha256']==read_json(BAKE/('pack-'+mode+'.json'))['outputs']['pages64.bin']['sha256']
    with path.open('rb') as f:
        for record in table['files'].values():
            f.seek(record['lba']*2048)
            h=hashlib.sha256();left=record['bytes']
            while left:
                data=f.read(min(1<<20,left))
                assert data
                h.update(data);left-=len(data)
            assert h.hexdigest()==record['sha256']
    return table

def program(a):
    p=WORK/'build'/a
    built=WORK/'builds'/a
    b=read_json(built/'build.json')
    assert b['revision']==SOURCE
    units={n:sha(p/'src'/n) for n in b['source']}
    assert units==b['source'],a
    assert sha(p/'src/h5.cpp')==units['game.cpp']
    assert b['input']==sha(p/'input.bin')==sha(p/'src/ee/replay.bin')
    assert sha(p/'material.bin')==b['material17']
    elf=reader(built/'H6.elf')
    assert elf['sha256']==b['elf']
    return dict(parameters=list(parameters(a)),elf=elf,source=signature(units),unitCount=len(units),
                input=b['input'],texture=b['material17'],library=b['library'],compiler=b['compiler'],
                sdk=signature(b['sdk']),layout=read_json(built/'map.json')['sizes'])

def inspect():
    programs={a:program(a) for a in PROGRAMS}
    files=['field.bin','blocker.u16','albedo.bin','flight.bin','wear.txt']
    data={}
    for mode in ('full','albedo','local','sun'):
        record=read_json(BAKE/('pack-'+mode+'.json'))
        assert record['config']==CONFIG
        for n,f in record['outputs'].items():
            data[mode+'/'+n]=reader(BAKE/mode/n)
            assert data[mode+'/'+n]==f
        files.append(mode+'.rgb')
    data.update({n:reader(BAKE/n) for n in files})
    base={n:reader(BASE/'builds'/n/'H6.elf') for n in set(PROGRAMS.values())}
    base.update(disc=reader(BASE/'candidate.iso'),master=reader(MASTER),pages=reader(ORIGINAL),
                anchored=reader(BASE/'assets/anchored.bin'))
    discs={n:iso(n,a) for n,a in IMAGES.items()}
    return dict(source=SOURCE,upstream='3e5acca7ef4e6fc27aeaaf09367b358c43bf98c8',
        bake=CONFIG,base=base,programs=programs,files=data,discs=discs)

def seal(init=False):
    ref=HERE/'results/release.json'
    measured=inspect()
    save(RESULTS/'regenerated17.json',measured)
    host={n:reader(BAKE/(n+'.exe')) for n in ('land17','sun17','index17')}
    save(RESULTS/'host-tools17.json',host)
    if init:
        assert not ref.exists()
        save(ref,measured)
    expected=read_json(ref)
    if measured!=expected:
        for key in expected:
            if measured.get(key)!=expected[key]:
                print('Mismatch',key,[x for x in expected[key] if expected[key].get(x)!=measured[key].get(x)])
        raise ValueError('Different release')
    result=dict(source=SOURCE,manifest=sha(ref),productDigest=signature(measured),programs=len(PROGRAMS),
                discs=len(IMAGES),bakeFiles=len(measured['files']),generatedUnits=sum(p['unitCount'] for p in measured['programs'].values()),
                play=measured['programs']['play17']['elf'],primary=measured['discs']['candidate']['sha256'])
    save(RESULTS/'seal17.json',result)
    print(result,flush=True)
if __name__=='__main__':seal(sys.argv[1:]==['--init'])
