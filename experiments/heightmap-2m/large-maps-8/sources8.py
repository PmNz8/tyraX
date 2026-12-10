"""Pin every executed EE binary to its inputs and store the small, exact translation units."""
from build8 import *
PIN="08ed62ad19d69a12492492a25f25d3cf4cf60702"
import zipfile,io,os,hashlib
from functools import lru_cache
R=D/'results'
def load(p):return json.loads(p.read_bytes())
def digest(body):return hashlib.sha256(body).hexdigest()
@lru_cache(None)
def version(commit):
    assert re.fullmatch('[a-f0-9]{40}',commit)
    paths=[str(p.relative_to(D.parent).as_posix())for folder in (D,SEVEN,OLD)for p in folder.iterdir()if p.suffix in ('.hpp','.cpp','.py')]
    # Only request sources present at that point in history.
    known=subprocess.check_output(['git','ls-tree','-r','--name-only',commit,'--','large-maps-6','large-maps-7','large-maps-8'],cwd=D.parent,text=True).splitlines()
    raw=subprocess.check_output(['git','-c','core.autocrlf=false','archive','--format=zip',commit,'--',*sorted(set(known)&set(paths))],cwd=D.parent)
    with zipfile.ZipFile(io.BytesIO(raw))as z:return {k:z.read(k) for k in z.namelist()if not k.endswith('/')}
def record(iso):
    disc=load(iso.with_suffix('.json'))
    assert base.sha(iso)==disc['sha256'] and iso.stat().st_size==disc['bytes']
    with iso.open('rb') as f:
        for name,x in disc['files'].items():
            f.seek(x['lba']*2048);left=x['bytes'];h=hashlib.sha256()
            while left:
                chunk=f.read(min(4<<20,left));assert chunk
                h.update(chunk);left-=len(chunk)
            assert h.hexdigest()==x['sha256'],name
    assert load(D/'builds/dvd/disc.json')==disc
    old=load(SEVEN/'results/SOURCES.json')
    assert old['disc']['files']['PAGES.BIN']['sha256']==disc['files']['PAGES.BIN']['sha256']
    forms={};blobs={}
    for folder in sorted((D/'builds').iterdir())+[R/'replay/Frozen-all-check']:
        rec=load(folder/'build.json');replay='main'not in rec
        arm='replay' if replay else folder.name
        commit=load(R/'replay/proof.json')['commit'] if replay else rec['commit']
        sources=version(commit)
        elf=folder/('H5.elf' if replay else 'H6.elf')
        assert native.sha(elf)==rec['elf']
        media=OLD/('ee/replay.bin' if replay else 'media/base.f32')
        parts=[media]
        if rec.get('frozen'):parts.append(R/'cuts.bin')
        assert digest(b''.join(p.read_bytes()for p in parts))==rec['input']
        paths={}
        for name,expected in rec['source'].items():
            if replay:
                filename=next(k+name for k in ['large-maps-8/','large-maps-7/','large-maps-6/']if k+name in sources)
            else:filename=rec['sourcePaths'][name]
            content=sources[filename]
            if name=='config.hpp':
                content=(b'#define H7_VARIANT 5122\n#define H7_LOG 0\n#define H8_OPT 11\n#define H8_POLICY 0\n' if replay else rec['preamble'].encode())+content
            if name=='h5.cpp' and replay:content=content.replace(b'U(m.vertices)',b'U(81*m.changed)')
            assert digest(content)==expected,(arm,commit,filename,digest(content),expected)
            paths[name]=filename
            blobs[expected+'/'+name]=content
        loc=lambda f:f.relative_to(D).as_posix()
        forms[arm]=dict(commit=commit,receipt=loc(folder/'build.json'),receiptSha=native.sha(folder/'build.json'),
            path=loc(elf),elf=rec['elf'],variant=rec.get('variant',5122),logger=rec.get('logger'),
            sourcePaths=paths,source=rec['source'],input=[p.relative_to(D.parent).as_posix() for p in parts],inputSha=rec['input'],
            options=rec.get('opt',11),policy=rec.get('policy',0),frozen=rec.get('frozen',0),
            mode=rec['mode'],scope=rec['scope'],validation=rec['validation'])
    assert {r['path'] for r in forms.values()}=={p.relative_to(D).as_posix() for p in D.rglob('*.elf')}
    assert forms['dvd']['elf']==disc['files']['TYRAX.ELF']['sha256']
    pc=load(R/'pc/build.json');data=version(pc['commit'])
    for k,h in pc['inputs'].items():
        body=next(data[p+k] for p in ['large-maps-8/','large-maps-7/','large-maps-6/'] if p+k in data)
        assert digest(body)==h,k
        blobs[h+'/'+k]=body
    archive=R/'source.zip'
    with zipfile.ZipFile(archive,'w')as z:
        for k,raw in sorted(blobs.items()):z.writestr(zipfile.ZipInfo(k),raw,compress_type=zipfile.ZIP_DEFLATED)
    runs={}
    for f in sorted(R.rglob('run.json')):
        rel=f.parent.relative_to(R);arm=rel.parts[0];rec=load(f)
        program=arm
        if arm=='pin':
            program=rel.parts[1]
            expected=old['builds'][program]['elf']
            expectedIso=old['master']['TyraX_H2_duze_mapy_etap6.iso'][1] if program=='control' else old['disc']['sha256']
            program='stage7/'+program
        else:
            if arm=='frozen':program=rel.parts[1]
            expected=forms[program]['elf']
            expectedIso=(disc if arm in ['final','dvd','heap','check']else old['disc'])['sha256']
        assert expected==rec['elf'],f
        if arm!='replay':assert rec['disc']==expectedIso,f
        runs[rel.as_posix()]=dict(build=program,settings=rec.get('config'),elf=expected,iso=rec.get('disc'),
            receipt=native.sha(f),raw={p.name:native.sha(p)for p in sorted(f.parent.iterdir())if p.name.startswith(('H6.','H7.','H4.')) or p.suffix in ('.mp4','.gz')})
    save(R/'SOURCES.json',dict(control=PIN,legacy=native.sha(SEVEN/'results/SOURCES.json'),master=old['master'],
        pc=pc,archive=native.sha(archive),builds=forms,disc=disc,runs=runs))
    print(len(forms),'guests,',len(runs),'runs,',len(blobs),'unique inputs')
if __name__=='__main__':record(Path(sys.argv[1]))
