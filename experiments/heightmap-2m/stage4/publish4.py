"""Assemble the measured project and the complete receipts outside the repository."""
import gzip,hashlib,PIL
from campaign import *
from tables4 import tables

FREEZE='6c11fc80c3f810b11190abe79b0cf65a47b095ca'
def archive(path):
    return zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED,compresslevel=6,strict_timestamps=False)

def bundle(w,dest):
    w=w.resolve()
    t=w/'stage4'
    dest=dest.resolve()
    assert not dest.is_relative_to(HERE.parent) and not (dest.parent/'TABLES.md').exists()
    dest.mkdir(exist_ok=False,parents=True)
    ref=S3/'results'
    old=read(ref/'manifest.json')
    src=runs(w,FINAL)
    info={k:old[k] for k in ('backup','pr','fixture','engineTree','world','height','profile','pcsx2','pcsx2SHA')}
    info.update(parent=PARENT,parentFreeze=old['freeze'],parentElf=old['winner'],
        reference={k:sha(ref/k) for k in ('game.zip','measurements.zip','visuals.zip','primary.json','visual.json','manifest.json')},
        freeze=FREEZE,variant=FINAL,winner=LOCK,python=sys.version.split()[0],numpy=np.__version__,pillow=PIL.__version__,
        cases={},builds={'stage3':old['builds'][WIN]},game={},code={})
    for p in sorted(HERE.iterdir()):
        if p.suffix in ('.py','.inc','.hpp'):
            info['code'][p.name]=hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    def entry(p):return p.relative_to(w).as_posix()
    def tree(folder):return sorted(p for p in folder.rglob('*') if p.is_file())
    def generated(label):
        root=t/label
        return tree(root/'game')+tree(root/'runtime')+sorted((root/'build').glob('*.cpp'))
    with archive(dest/'game.zip') as z:
        build=t/FINAL/'build'
        assert sha(build/'H2.elf')==LOCK
        for p in generated(FINAL)+[build/f for f in ('build.json','static.json','libtyra.a','H2.elf')]+[src/'T1-1/H2.iso']:
            info['game'][entry(p)]=sha(p)
            z.write(p,entry(p))
    (dest/'H2-stage4.iso.gz').write_bytes(gzip.compress((src/'play/H2.iso').read_bytes(),mtime=0))
    with archive(dest/'measurements.zip') as z:
        for folder in sorted((w/'runs').glob('s4-*')):
            label=folder.name[3:]
            variant='stage3' if label.startswith('ref') else label.removesuffix('-repeat')
            build=t/variant/'build'
            if variant not in info['builds']:
                meta=info['builds'][variant]=read(build/'build.json')
                assert meta['elf']==sha(build/'H2.elf') and meta['library']==sha(build/'libtyra.a')
                if variant!=FINAL:
                    z.write(build/'build.json',entry(build/'build.json'))
                    if variant in OPTIONS:
                        z.write(build/'static.json',entry(build/'static.json'))
                        z.writestr(entry(build/'image.json'),json.dumps(dict(load=load_size(build/'H2.elf'),elf=meta['elf'])))
                    for p in generated(variant):
                        same=t/FINAL/p.relative_to(t/variant)
                        if not same.is_file() or sha(same)!=sha(p):z.write(p,entry(p))
            meta=info['builds'][variant]
            for p in sorted(folder.iterdir()):
                if not p.is_dir():continue
                receipt=read(p/'guest/run.json')
                assert receipt['passed'] and receipt['pine_entry']['matches_elf'] and not receipt['hostfs']
                assert '-unlimited' in receipt.pop('command') and profile(p)==info['profile']
                receipt.pop('reads',None)
                key=entry(p)
                digest=receipt['embedded_elf']['sha256']
                assert digest==meta['elf']==read(p/'case.json')['elf']
                assert receipt['image_sha256']==sha(p/'H2.iso')==read(p/'H2.layout.json')['sha256']
                assert receipt['pcsx2_sha256']==info['pcsx2SHA']
                data=receipt.get('payload_sha256')
                if data:
                    assert data==sha(p/'guest/payload.bin')
                    z.write(p/'guest/payload.bin',key+'/guest/payload.bin')
                else:assert p.name in ('play','bad')
                info['cases'][key]=dict(build=variant,elf=digest,iso=receipt['image_sha256'],transfer=data)
                z.writestr(key+'/guest/run.json',json.dumps(receipt,indent=2))
                for f in [p/'case.json',p/'H2.layout.json',*p.glob('*.CFG')]:z.write(f,entry(f))
        raw=(t/'collision.txt').read_bytes()
        z.writestr('stage4/collision.txt',raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig'))
        with zipfile.ZipFile(ref/'measurements.zip') as other:z.writestr('profile.ini',other.read('profile.ini'))
    for name in ['visual.json','comparisons.png']:shutil.copyfile(t/'visual'/name,dest/name)
    for name in ('primary.json','diagnostics.json','screen.json','confirmation.json'):shutil.copyfile(t/name,dest/name)
    save(dest/'manifest.json',info)
    write(dest/'SHA256SUMS',''.join(sha(f)+'  '+f.name+'\n' for f in sorted(dest.iterdir()) if f.name!='SHA256SUMS'))
    tables(t,dest.parent/'TABLES.md')
    print(len(info['cases']),'boots',len(info['game']),'game files',[(p.name,p.stat().st_size) for p in dest.glob('*.zip')])
if __name__=='__main__':bundle(Path(sys.argv[1]),Path(sys.argv[2]))
