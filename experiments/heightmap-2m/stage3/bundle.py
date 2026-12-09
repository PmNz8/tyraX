"""Assemble the Stage 3 evidence in a new external directory. Never publish over Compact."""
from appendix import tables
from observe import *
import gzip, json, shutil
import PIL

BACKUP='9589c38d45f99c633933e830b774d9a554da4180'
LOCK='25186bae0777dd6af4e7049fb2c7ca0814e038a6'
def archive(path):
    return zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED,compresslevel=6,strict_timestamps=False)

def bundle(w,dest):
    w=w.resolve()
    t=w/'stage3'
    dest=dest.resolve()
    assert not dest.parent.is_relative_to(BASE) and not (dest.parent/'TABLES.md').exists()
    dest.mkdir(exist_ok=False,parents=True)
    ref=read(OLD/'recovery/manifest.json')
    control=read(OLD/'results/manifest.json')
    src=current(w)
    info=dict(backup=BACKUP,pr=ref['pr'],freeze=LOCK,variant=WIN,fixture=ref['fixture'],
        engineTree=ref['engineTree'],compactElf=ref['elf'],compactTransport=ref['stage2TransportSHA'],
        compactMeasurements=sha(OLD/'results/measurements.zip'),compactManifest=sha(OLD/'recovery/manifest.json'),
        world=control['world'],height=ref['height'],profile=ref['profile'],pcsx2=ref['pcsx2'],pcsx2SHA=ref['pcsx2SHA'],
        python=sys.version.split()[0],numpy=np.__version__,pillow=PIL.__version__,cases={},builds={},game={},code={})
    assert info['compactMeasurements']==ref['artifacts']['../results/measurements.zip']
    for p in sorted(HERE.iterdir()):
        if p.suffix in ('.py','.inc','.hpp'):
            info['code'][p.name]=hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    def entry(p):return p.relative_to(w).as_posix()
    def tree(folder):return sorted(p for p in folder.rglob('*') if p.is_file())
    def generated(label):
        root=t/label
        return tree(root/'game')+tree(root/'runtime')+sorted((root/'build').glob('*.cpp'))
    with archive(dest/'game.zip') as z:
        build=t/WIN/'build'
        for p in generated(WIN)+[build/f for f in ('build.json','static.json','libtyra.a','H2.elf')]+[src/'T1-1/H2.iso']:
            info['game'][entry(p)]=sha(p)
            z.write(p,entry(p))
        info['winner']=sha(build/'H2.elf')
    (dest/'H2-stage3.iso.gz').write_bytes(gzip.compress((src/'play/H2.iso').read_bytes(),mtime=0))
    with archive(dest/'measurements.zip') as z:
        for folder in sorted((w/'runs').glob('s3-*')):
            label=folder.name[3:]
            variant='control' if label.startswith('control') else label
            build=t/variant/'build'
            if variant not in info['builds']:
                meta=info['builds'][variant]=read(build/'build.json')
                assert meta['elf']==sha(build/'H2.elf') and meta['library']==sha(build/'libtyra.a')
                if variant not in ('control',WIN):
                    for p in [build/'build.json',*generated(variant)]:z.write(p,entry(p))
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
        z.writestr('stage3/collision.txt',raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig'))
        with zipfile.ZipFile(OLD/'results/measurements.zip') as refzip:z.writestr('profile.ini',refzip.read('profile.ini'))
    with archive(dest/'visuals.zip') as z:
        for p in tree(t/'visual'):
            if p.suffix in ('.json','.png'):z.write(p,p.name)
    for name in ['visual.json','motion.png','legacy-1188-panel.png','central-1092-panel.png','pivot-600-panel.png','live-1096-panel.png']:
        shutil.copyfile(t/'visual'/name,dest/name)
    for name in ('primary.json','diagnostics.json'):shutil.copyfile(t/name,dest/name)
    save(dest/'manifest.json',info)
    write(dest/'SHA256SUMS',''.join(sha(f)+'  '+f.name+'\n' for f in sorted(dest.iterdir()) if f.name!='SHA256SUMS'))
    tables(t,dest.parent/'TABLES.md')
    print(len(info['cases']),'boots',len(info['game']),'game files',[(p.name,p.stat().st_size) for p in dest.glob('*.zip')])
if __name__=='__main__':bundle(Path(sys.argv[1]),Path(sys.argv[2]))
