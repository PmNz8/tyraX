"""Verify the published Stage 4 game and raw captures using only the standard library."""
from pathlib import Path
import gzip, hashlib, json, sys, zipfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'stage3'
def sha(data):return hashlib.sha256(data).hexdigest()
def load(p):return json.loads(p.read_bytes())

def verify(result,output):
    assert __debug__, 'Run Python with assertions enabled'
    files=(result/'SHA256SUMS').read_text().splitlines()
    for line in files:
        digest,name=line.split()
        assert sha((result/name).read_bytes())==digest,name
    m=load(result/'manifest.json')
    for f,digest in m['code'].items():
        assert sha((HERE/f).read_bytes().replace(b'\r\n',b'\n'))==digest,f
    for f,digest in m['reference'].items():assert sha((OLD/'results'/f).read_bytes())==digest,f
    assert sha((HERE.parent/'inputs/HEIGHT.BIN').read_bytes())==m['height']
    ref=load(OLD/'results/manifest.json')
    assert m['parentElf']==ref['winner'] and m['profile']==ref['profile'] and m['engineTree']==ref['engineTree']
    assert m['fixture']==ref['fixture'] and m['winner']==m['builds'][m['variant']]['elf']
    game='stage4/'+m['variant']+'/'
    label='runs/s4-'+m['variant']+'/'
    iso=gzip.decompress((result/'H2-stage4.iso.gz').read_bytes())
    with zipfile.ZipFile(result/'game.zip') as project,zipfile.ZipFile(result/'measurements.zip') as raw:
        assert set(project.namelist())==set(m['game'])
        for name,digest in m['game'].items():assert sha(project.read(name))==digest,name
        elf=project.read(game+'build/H2.elf')
        assert sha(elf)==m['winner']
        assert sha(project.read(game+'build/libtyra.a'))==m['builds'][m['variant']]['library']
        assert sum(name.startswith(game+'game/') for name in m['game'])==81
        assert sum(name.startswith(game+'runtime/') for name in m['game'])==12
        for name,digest in m['builds'][m['variant']]['sources'].items():
            matches=[p for p in m['game'] if p.endswith('/'+name)]
            assert any(m['game'][p]==digest for p in matches),name
        assert raw.testzip() is None
        assert sorted(k.removesuffix('/guest/run.json') for k in raw.namelist() if k.endswith('/guest/run.json'))==sorted(m['cases'])
        for key,c in m['cases'].items():
            r=json.loads(raw.read(key+'/guest/run.json'))
            layout=json.loads(raw.read(key+'/H2.layout.json'))
            assert r['passed'] and not r['hostfs'] and r['pine_entry']['matches_elf']
            assert r['pcsx2_sha256']==m['pcsx2SHA'] and layout['sha256']==r['image_sha256']==c['iso']
            assert c['elf']==r['embedded_elf']['sha256']==m['builds'][c['build']]['elf']==layout['files']['TYRAX.ELF']['sha256']
            cfg=json.loads(raw.read(key+'/case.json'))
            assert cfg['elf']==c['elf'] and cfg['case']==key.split('/')[-1]
            for f in ('H2.CFG','STAGE2.CFG'):
                if f in layout['files']:assert sha(raw.read(key+'/'+f))==layout['files'][f]['sha256']
            if key!=label+'bad':assert layout['files']['HEIGHT.BIN']['sha256']==m['height']
            if c['transfer']:assert sha(raw.read(key+'/guest/payload.bin'))==c['transfer']==r['payload_sha256']
            elif key==label+'play':
                a=r['mailbox_sample_words']
                assert a[1]==0 and a[11]>1 and a[20]
            else:
                a=r['mailbox_sample_words']
                assert key==label+'bad' and a[1]==2 and a[4]==11
        with zipfile.ZipFile(OLD/'results/measurements.zip') as controls:
            assert raw.read('profile.ini')==controls.read('profile.ini')
            for k in load(result/'primary.json')['main']['boots']:
                for name in ['H2.CFG','STAGE2.CFG']:
                    assert raw.read(label+k+'/'+name)==controls.read('runs/s3-'+ref['variant']+'/'+k+'/'+name),(k,name)
                assert m['cases'][label+k]['elf']==m['winner']
        for case,data in [('T1-1',project.read(label+'T1-1/H2.iso')),('play',iso)]:
            layout=json.loads(raw.read(label+case+'/H2.layout.json'))
            assert sha(data)==layout['sha256'] and len(data)==layout['bytes']
            assert ('STAGE2.CFG' in layout['files'])==(case=='T1-1')
            for name,f in layout['files'].items():
                start=2048*f['lba']
                payload=data[start:start+f['size']]
                assert sha(payload)==f['sha256'],name
                if name=='TYRAX.ELF':assert payload==elf
                if name=='HEIGHT.BIN':assert sha(payload)==m['height']
                if name in ('H2.CFG','STAGE2.CFG'):assert payload==raw.read(label+case+'/'+name)
        assert raw.read(label+'play/H2.CFG')==raw.read(label+'T1-1/H2.CFG')
    perf=load(result/'primary.json')
    assert len(perf['guard'])==12 and all(v['passed'] for v in perf['guard'].values())
    assert max(g['charged'] for g in perf['guard'].values())<=4507929
    for case,g in perf['guard'].items():
        assert g['reference']==load(OLD/'results/primary.json')['guard'][case]['charged']
        assert g['limit']==g['reference']*105//100 and g['charged']<=g['limit']
        assert g['charged']==perf['main']['memory'][case]['envelope']+g['sharedImage']+g['sharedHeap']
    assert all(not x['output'] for x in perf['comparisons'].values())
    d=perf['main']['pooled']
    assert d['n']==64488 and d['above10']==0 and d['counts']['triangles']['max']==7136
    diag=load(result/'diagnostics.json')
    assert all(v['identical'] for v in diag['traces'].values())
    assert all(not v['output'] for v in [*diag['observers'].values(),*diag['extra'].values(),*diag['probes'].values()])
    assert all(v['audit']['boxChecks'] and v['audit']['commandChecks'] for v in load(result/'confirmation.json').values())
    v=load(result/'visual.json')
    assert sum(d['pairs'] for d in v.values())==760 and sum(d['rgb'] for d in v.values())==97
    with zipfile.ZipFile(OLD/'results/visuals.zip') as z:
        for key,d in v.items():
            assert not (d['changedRecords'] or d['changedRGB'] or d['suspect'] or d['over1mm'] or d['output'])
            hist=json.loads(z.read(key+'.json'))
            assert d['camera']==hist['camera']
            assert hist['frames'].keys()==d['frames'].keys() and hist['RGB'].keys()==d['shots'].keys()
            for f,r in d['frames'].items():assert r['equal'] and r['digest']==hist['frames'][f]['hashes'][1]
            for f,r in d['shots'].items():assert r['sha256']==hist['RGB'][f]['hashes'][1] and not r['changed']['count']
    output.mkdir(exist_ok=True,parents=True)
    file=output/'H2-stage4.iso'
    if file.exists():assert file.read_bytes()==iso
    else:file.write_bytes(iso)
    print(len(m['cases']),'verified boots, 12 matched main starts, 760 paired surfaces, 97 RGB pairs')
    print(file,sha(iso))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Remove -O before verification')
    verify(Path(sys.argv[2]) if len(sys.argv)>2 else HERE/'results',Path(sys.argv[1]))
