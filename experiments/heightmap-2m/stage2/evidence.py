"""Create the reproducible Stage 2 evidence archive. No SDK, BIOS or host paths."""
from measure import *
from tables import write_tables
import gzip,shutil
import PIL
def publish(w):
    result=HERE/'results'
    result.mkdir(exist_ok=True)
    work=w/'stage2'
    s=read(work/'summary.json')
    assert s['main']['compact']['pooled']['n']==64488
    write_tables(s,HERE/'TABLES.md',read(work/'visual/visual.json'))
    shutil.copyfile(work/'summary.json',result/'summary.json')
    old=read(BASE/'results/manifest.json')
    labels=['grid','resident','direct','compact','base-film','compact-film','compact-object','base-fast','compact-fast']
    info=dict(baseline='5a818eec56af67e65af649f9c22726ef43a2eb1c',freeze='9b96f1f0',fixture=old['reference'],
       profile=old['profile'],world=old['world'],height=old['height']['sha256'],baseZip=sha(BASE/'results/measurements.zip'),
       python=sys.version.split()[0],numpy=np.__version__,pillow=PIL.__version__,builds={},cases={},code={})
    for f in [*HERE.glob('*.py'),*HERE.glob('*.cpp'),*HERE.glob('*.hpp')]:
        info['code'][f.name]=hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    main=w/'runs/s2-compact'
    (result/'H2-compact.iso.gz').write_bytes(gzip.compress((main/'play/H2.iso').read_bytes(),mtime=0))
    with zipfile.ZipFile(result/'measurements.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        def add(f):z.write(f,f.relative_to(w).as_posix())
        for label in labels:
            path=work/label
            d=read(path/'build/build.json')
            assert d['elf']==sha(path/'build/H2.elf') and d['library']==sha(path/'build/libtyra.a')
            info['builds'][label]=d
            add(path/'build/build.json')
            if label=='compact':
                for f in (path/'runtime').iterdir():add(f)
                add(path/'build/static.json')
        for label in ['verify2','s2-base',*['s2-'+k for k in labels]]:
            for p in sorted((w/'runs'/label).iterdir()):
                if not p.is_dir():continue
                receipt=read(p/'guest/run.json')
                assert receipt['passed'] and receipt['pine_entry']['matches_elf'] and not receipt['hostfs']
                assert '-unlimited' in receipt.pop('command') and profile(p)==old['profile']
                receipt.pop('reads',None)
                key=p.relative_to(w).as_posix()
                digest=receipt['embedded_elf']['sha256']
                manifest=old['builds']['H2-final'] if label in ('s2-base','verify2') else info['builds'][label[3:]]
                assert digest==manifest['elf']==read(p/'case.json')['elf']
                assert receipt['image_sha256']==sha(p/'H2.iso')==read(p/'H2.layout.json')['sha256']
                assert receipt['pcsx2_sha256']==old['cases']['runs/H2/turn']['pcsx2_sha256']
                data=receipt.get('payload_sha256')
                if data:
                    assert data==sha(p/'guest/payload.bin')
                    add(p/'guest/payload.bin')
                else:assert p.name in ('play','bad')
                info['cases'][key]=dict(elf=digest,iso=receipt['image_sha256'],transfer=data,pcsx2=receipt['pcsx2_sha256'])
                z.writestr(key+'/guest/run.json',json.dumps(receipt,indent=2))
                for f in [p/'case.json',p/'H2.layout.json',*p.glob('*.CFG')]:add(f)
        for f in (work/'visual').glob('*'):
            if f.suffix in ('.png','.json'):add(f)
        for check in ['check.txt','gridtest.txt']:
            buf=(work/check).read_bytes()
            z.writestr('stage2/'+check,buf.decode('utf-16' if buf.startswith(b'\xff\xfe') else 'utf-8-sig'))
        with zipfile.ZipFile(BASE/'results/measurements.zip') as oldzip:z.writestr('profile.ini',oldzip.read('profile.ini'))
    for name in ['visual.json','motion.png','legacy-1188-panel.png','central-1092-panel.png']:
        shutil.copyfile(work/'visual'/name,result/name)
    save(result/'manifest.json',info)
    write(result/'SHA256SUMS',''.join(sha(f)+'  '+f.name+'\n' for f in sorted(result.iterdir()) if f.name!='SHA256SUMS'))
    print(len(info['cases']),'boots',[(f.name,f.stat().st_size) for f in result.iterdir()])
if __name__=='__main__':publish(Path(sys.argv[1]).resolve())
