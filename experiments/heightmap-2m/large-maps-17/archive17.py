"""Create and read back private experiment archives without collecting PCSX2 data trees."""
from pathlib import Path
import argparse,hashlib,json,zipfile
from matrix17 import WORK,RESULTS,plan,ready,GROUPS,read_json
from bake17 import BAKE,BASE,HERE,sha
from release17 import PROGRAMS,IMAGES

EXCLUDE={'.nvm','.ps2','.p2s','.rom','.p2m','.p2m2','.mec','.key','.pem'}
TYPES=('generated','fields','screening','evidence','captures','parent')

def files(folder,kind):
    # The only data from a guest directory is the named command, log,
    # optional INI and framebuffer stream. Never recurse into its data root.
    if kind=='captures':
        for p in (folder/'runs').glob('*/*/elf/H6.gs'):
            if p.stat().st_size:yield p
    if kind in ('screening','evidence'):
        for p in (folder/'results').rglob('*'):
            if p.is_file():
                assert p.suffix.lower() in {'.txt','.log','.csv','.json','.gz','.cfg','.done','.sum','.npz','.png'}
                yield p
        for match in ('runs/*/*/emulog.txt','runs/*/*/elf/H6.cfg','runs/*/*/data/PCSX2/inis/PCSX2.ini',
                      'pad-standalone/emulog.txt','pad-standalone/data/PCSX2/inis/PCSX2.ini',
                      'pad-valley/data/PCSX2/inis/PCSX2.ini'):
            yield from folder.glob(match)
        # A machine pause or a failed startup may precede a completed
        # run. Preserve its logs and any partial guest output separately.
        for pattern in ('emulog.txt','stdout.txt','host.json','run.json','elf/H6.cfg',
                        'elf/H6.done','elf/H6.bin','elf/H7.sum','elf/H16.bin','elf/H17.bin'):
            yield from folder.glob('interrupted/*/'+pattern)
    if kind=='screening' and not (folder/'build').is_dir():
        assert (folder/'results/controller16.json').is_file()
        return
    if kind in ('generated','screening'):
        for program in sorted((folder/'build').iterdir()):
            if not program.is_dir():continue
            if kind=='generated':assert program.name in PROGRAMS
            for p in (program/'src').rglob('*'):
                if p.is_file():yield p
            names=['input.bin','material.bin','compile.log','link.log','size.txt','h4.su']
            if kind=='generated':names+=['h4.o','h4.sym','h4.map','layout.txt','symbols.txt','h4.d']
            for name in names:
                if (program/name).is_file():yield program/name
            for name in ('H6.elf','map.json','build.json'):
                p=folder/'builds'/program.name/name
                if p.is_file():yield p
        for p in folder.glob('*.json'):yield p
    if kind=='fields':
        ref=read_json(HERE/'results/release.json')
        for n,r in ref['files'].items():
            f=folder/n
            assert f.stat().st_size==r['bytes'] and sha(f)==r['sha256']
            yield f
        yield from folder.glob('*.json')
        for name in ('sun17.exe','land17.exe','index17.exe'):yield folder/name

def inventory(kind,pilot):
    pairs=[]
    def add(folder,prefix,which):
        for p in files(folder,which):
            assert p.is_file() and p.resolve().is_relative_to(folder.resolve()),p
            path=p.relative_to(folder)
            assert p.suffix.lower() not in EXCLUDE and 'bios' not in path.as_posix().lower()
            pairs.append((prefix+'/'+path.as_posix(),p))
    if kind=='fields':
        add(BAKE,'dane',kind)
    elif kind=='parent':
        control=read_json(BASE/'results/standalone16.json')
        assert not control['hostfs'] and not control['override']
        assert control['disc']==read_json(HERE/'results/release.json')['base']['disc']['sha256']
        for speed in (20,40):
            job=read_json(BASE/'results/C16'/f'speed{speed}-q1_10_1_3'/'run.json')
            assert job['disc']==control['disc'] and job['profile']==control['profile']
        add(BASE,'base/game','evidence')
    elif kind=='screening':
        assert pilot and (pilot/'results').is_dir()
        add(pilot,'screening',kind)
        add(pilot,'screening','captures')
    else:
        if kind in ('captures','evidence'):
            jobs=plan(list(GROUPS)+['flyby'])
            assert all(ready(a,l) for g,a,l in jobs)
        add(WORK,'final',kind)
        if kind=='evidence':add(BASE,'base/game',kind)
        if kind=='generated':
            assert all((WORK/'build'/name/'src/h5.cpp').is_file() for name in PROGRAMS)
            assert all((WORK/(name+'.json')).is_file() for name in IMAGES)
    if kind in ('fields','generated','evidence'):
        pairs.append(('release.json',HERE/'results/release.json'))
    assert pairs and len({k.casefold() for k,_ in pairs})==len(pairs)
    return sorted(pairs)

def header(name,packed):
    info=zipfile.ZipInfo(name,date_time=(2026,12,12,0,0,0))
    assert not name.startswith('/') and '..' not in Path(name).parts and ':' not in name
    info.compress_type=zipfile.ZIP_DEFLATED if packed else zipfile.ZIP_STORED
    if packed:info.compress_level=1
    return info

def readback(path):
    with zipfile.ZipFile(path) as src:
        items=json.loads(src.read('FILES17.json'))['files']
        assert sorted(src.namelist())==sorted(['FILES17.json',*items])
        for k,r in items.items():
            assert src.getinfo(k).file_size==r['bytes']
            with src.open(k) as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
            assert r['sha256']==digest,k
    return dict(members=len(items),uncompressed=sum(r['bytes'] for r in items.values()),
                bytes=path.stat().st_size,sha256=sha(path),name=path.name)

def pack(folder,kind,pilot):
    folder.mkdir(exist_ok=True,parents=True)
    target=folder/(kind+'.zip')
    if not target.exists():
        pairs=inventory(kind,pilot)
        print(kind,len(pairs),sum(p.stat().st_size for n,p in pairs),flush=True)
        tmp=target.with_suffix('.partial')
        assert not tmp.exists() and not target.exists()
        records={}
        with zipfile.ZipFile(tmp,'x',allowZip64=True) as dst:
            for n,p in pairs:
                size=p.stat().st_size
                h=hashlib.sha256()
                hd=header(n,p.suffix.lower() not in {'.npz','.gz','.png'})
                hd.file_size=size
                with p.open('rb') as src,dst.open(hd,'w',force_zip64=size>2_000_000_000) as stream:
                    while chunk:=src.read(2**20):
                        stream.write(chunk)
                        h.update(chunk)
                assert p.stat().st_size==size
                records[n]=dict(bytes=size,sha256=h.hexdigest())
                if size>2**28 or len(records)%500==0:print(kind,len(records),n,flush=True)
            index=dict(kind=kind,files=records)
            dst.writestr(header('FILES17.json',True),json.dumps(index,indent=2,sort_keys=True).encode()+b'\n')
        print('Readback',kind,flush=True)
        result=readback(tmp)
        assert not target.exists()
        tmp.rename(target)
        result['name']=target.name
    else:
        # A previous archive is immutable. Fail if its inputs have changed.
        result=readback(target)
        with zipfile.ZipFile(target) as src:
            records=json.loads(src.read('FILES17.json'))['files']
        pairs=inventory(kind,pilot)
        assert sorted(records)==[n for n,p in pairs]
        for n,p in pairs:assert records[n]['sha256']==sha(p),n
    receipt=target.with_suffix('.json')
    if receipt.exists():assert read_json(receipt)==result
    else:receipt.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(result,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    parser.add_argument('categories',nargs='+',choices=TYPES)
    parser.add_argument('--pilot',type=Path)
    args=parser.parse_args()
    for kind in args.categories:pack(args.destination,kind,args.pilot)
