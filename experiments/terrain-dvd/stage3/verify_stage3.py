"""Check exact ZIP membership and SHA-256, then independently check the main experimental assertions."""
import argparse,csv,gzip,hashlib,io,json,re
from pathlib import Path,PurePosixPath
from zipfile import ZipFile

def main(path):
    digest=lambda b:hashlib.sha256(b).hexdigest()
    with ZipFile(path) as z:
        def data(name):return z.read(name)
        def obj(name):return json.loads(data(name))
        def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress(data(name)).decode())))
        manifest=obj('manifest.json')['files'];names=z.namelist()
        assert len(names)==len(set(names)) and set(names)==set(manifest)|{'manifest.json'}
        for name,value in manifest.items():
            b=data(name)
            assert len(b)==value['bytes'] and digest(b)==value['sha256'],name
        for md in ('report.md','repro.md','game/README.md'):
            for link in re.findall(r'\]\(([^)]+)\)',data(md).decode('utf8')):
                assert str(PurePosixPath(md).parent/link) in manifest,(md,link)
        for arm,files in obj('overlays/index.json').items():
            for fn,sha in files.items():
                assert Path(fn).name==fn and digest(data('overlays/blobs/'+sha))==sha,(arm,fn)
        ov=obj('overlays/index.json')
        assert {k for k in ov['S2b'] if ov['S2b'][k]!=ov['S3b'][k]}=={'regular_store.hpp','materialized.json'}
        base=obj('controls/inputs.json')
        assert base['stage2']=='7c9e449d9bfe77c8e18c58bd833c671bb5e7c0df'
        disk=data('game/Skalna-Dolina-etap3.iso');elf=data('game/Skalna-Dolina-etap3.elf')
        layout=obj('game/layout.json');receipt=obj('game/run.json')
        assert digest(disk)==layout['sha256']==receipt['image_sha256']
        assert receipt['passed'] and obj('game/flight.json')['passed']
        for k,it in layout['files'].items():
            start=it['lba']*2048
            item=disk[start:start+it['size']]
            assert digest(item)==it['sha256'],k
            if k=='SLUS_999.99':assert item==elf and digest(item)==receipt['embedded_elf']['sha256']
        assert 'STAGE2.CFG' not in layout['files'] and 'QINDEX.BIN' in layout['files']
        stock=rows('controls/q2-original-paced40/guest/frames.csv.gz')[1320:1500]
        assert len(stock)==180 and sum(int(r['q_splits']) for r in stock)==sum(int(r['q_merges']) for r in stock)==90
        assert {int(r['clock_stride1']) for r in stock}=={6592,8096}
        assert {int(r['q_cutHash'])&0x7fffffff for r in stock}=={48}
        assert all(int(r['q_realReads'])==int(r['q_geometryDone'])==int(r['q_queue'])==0 for r in stock)
        def changes(values):return sum(a!=b for a,b in zip(values,values[1:]))
        for arm in ('Q2','S1c','S2b','S3b'):
            r=rows('stability/'+arm+'/signatures.csv.gz')
            sig=[x['surfaceSHA256'] for x in r];assert len(r)==2040
            assert changes(sig[1800:1920])==(119 if arm=='Q2' else 0)
            assert changes(sig[1919:])>0
        for arm in ('Q2','S1c','S2b','S3b'):
            c=obj('controls/'+arm+'/controls.json');ready=c['ready'];cold=c['cold']
            assert ready['firstPublication']==0 and ready['firstPublicationCounters']['q_realReads']==0 and ready['firstPublicationCounters']['q_geometryDone']==0
            assert (cold['firstPublication'] is None or cold['firstPublication']>ready['firstPublication']) and ready['start']['q_ready']>cold['start']['q_ready']
            if arm in ('S2b','S3b'):assert c['fault']['crcFailures'] and c['fault']['failedOpticalCompletions']
        seven=obj('quality/S3b/seven.json')
        assert len(seven)==7 and sum(r['nearP95']<=.10 and r['nearMissing']==0 for r in seven)==4
        sevenGS=obj('quality/GS/reconstructed/seven.json')
        assert len(sevenGS)==7 and sum(r['nearP95']<=.10 and r['nearMissing']==0 for r in sevenGS)==5
        totals=0
        for arm,n in [('legacy',9780),('central',8220),('pace20',1500),('pace40',1500)]:
            for i in range(1,4):
                p=f'runtime/cold/{arm}-{i}/'
                r=rows(p+'guest/frames.csv.gz');totals+=len(r)
                assert [int(x['clock_index']) for x in r]==list(range(n))
                meta=obj(p+'guest/run.json');assert meta['passed']
                assert meta['embedded_elf']['sha256']==obj('builds/S3b.json')['elf_sha256']
                measured=obj('clocks/S3b-full.json')[f'{arm}-{i}']
                ticks=[int(row['clock_loop'])-(int(row['clock_stall']) if arm.startswith('pace') else 0) for row in r[1:]]
                assert abs(max(ticks)/294912-measured['workClock']['max'])<1e-8
                assert sum(t>2949120 for t in ticks)==measured['workOver10']
        for variant,cap in [('S2b',64),('S3b',96)]:
            sr=f'ram/{variant}/';ram=obj(sr+'ledger/high-water.json')
            left=rows(sr+'runs/long-strip/guest/cache-frames.csv.gz');right=rows(sr+'runs/long-zero/guest/cache-frames.csv.gz')
            led=rows(sr+'ledger/long-strip-ledger.csv.gz')
            assert len(led)==len(left)==len(right)==ram['samples'] and int(left[-1]['frame'])==29459
            assert max(int(l['fullTerrain'])+int(r['nestedStackHigh']) for l,r in zip(led,left))==ram['peak']['charged']
            assert all(int(r['slotUse'])<=cap and int(r['arenaHigh'])<=3145728 for r in left)
            assert obj(sr+'runs/long-strip/guest/run.json')['embedded_elf']==obj(sr+'runs/long-zero/guest/run.json')['embedded_elf']
            for speed in (20,40):
                root=f'deadlines/{variant}/{speed}/'
                es=rows(root+'episodes.csv.gz');held=[r for r in es if int(r['duration'])>=30]
                ok=sum(r['delayFrames']!='' and int(r['delayFrames'])<=30 for r in held)
                m=obj(root+'deadlines.json');assert (len(held),ok)==(m['held30'],m['within30'])
        for arm in ('S2','S3'):
            results=obj('scaling/'+arm+'/scaling.json')
            assert len(results)==12 and all(r['finalHoldSignatures']==1 and r['restartPublications']>0 for r in results)
            assert {(r['radius'],r['AGL'],r['latencyFrames']) for r in results if r['world']==8192}=={(s,h,d) for s in (4000,4096) for h in (30,500) for d in (0,6)}
        print(f'{len(manifest)} matching payloads, {totals} measured frames, paired RAM and playable ISO verified')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path)
    main(p.parse_args().archive)
