"""Verify the independently built PR 24 baseline before stage 17."""
import os,sys,zipfile,hashlib
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import stats16 as stats
from paths16 import WORK,RESULTS,read_json,save_json,sha
import json
base=WORK.parent
pr=read_json(base/'proof/pr24.json')
assert pr['headRefOid']=='3e5acca7ef4e6fc27aeaaf09367b358c43bf98c8'
assert pr['state']=='OPEN' and pr['isDraft'] and not pr['mergedAt']
manifest=base/'receipts/SOURCES.json'
assert sha(manifest)==sha(base/'pr24/results/SOURCES.json')
index=read_json(manifest)
out=read_json(RESULTS/'rebuilt-minC-C16-CX.json')
assert out['source']==index['commit']=='47de9c55069e953f35d32b6c97e734bf2adaf316'
assert out['archive']==index['archive']==sha(base/'pr24/results/source.zip')
assert len(out['regenerated'])==12 and index['selected']=='minC'
for k,s in out['programs'].items():
    assert index['builds'][k]['catalogue']=='anchored'
    assert s==index['builds'][k]['elf']==sha(WORK/'builds'/k/'H6.elf')
assert read_json(WORK/'candidate.json')==index['disc']
assert out['disc']==index['disc']['sha256']==sha(WORK/'candidate.iso')
with zipfile.ZipFile(sys.argv[1]) as z:
    assert z.read('Etap16_WYNIKI/wyniki/SOURCES.json')==manifest.read_bytes()
    checks=json.loads(z.read('Etap16_WYNIKI/wyniki/rebuild16.json'))
assert checks['publicReceipts']==sha(manifest)
for k,s in out['programs'].items():assert checks['receipt']['programs'][k]==s
assert checks['receipt']['disc']==out['disc']
ordinary=read_json(RESULTS/'standalone16.json')
assert not ordinary['hostfs'] and not ordinary['override'] and ordinary['disc']==out['disc']
assert ordinary['elf']==out['programs']['minC'] and ordinary['profile']==index['profile']
assert ordinary['busyPages']>10 and ordinary['pagePeak']==51
assert ordinary['shots'] and ordinary['walkSamples'] and ordinary['fastSamples'] and ordinary['flySamples']
assert len(ordinary['poses'])>1 and len(ordinary['clips'])>1 and ordinary['propPeak']>16
results={}
for speed in (20,40):
    label=f'speed{speed}-q1_10_1_3'
    info=read_json(RESULTS/'C16'/label/'run.json')
    assert info['profile']==ordinary['profile'] and info['elf']==out['programs']['C16']
    assert info['disc']==out['disc'] and '-elf' in info['flags']
    report=stats.reduce('C16',label,True)
    pop=report['pop']['visible']
    assert pop['n']>0 and pop['completed']>0
    m,_,rows=stats.read(RESULTS/'C16'/label)
    assert all(r['actors']==568 for r in rows[m['prepare']:] if not r['screen']&1)
    peak=[int(pop['n'+str(i)]['peak']) for i in range(3)]
    assert all(peak) and report['switches']>0 and not report['dropped']
    results[label]=dict(**{n:pop[n] for n in ('n','service','over10','late','lost','reads','readBytes','completed','evicts','metres','blocked')},
        trace=report['trace'],sidecar=report['sidecar'],config=info['config'],lodPeaks=peak,switches=report['switches'])
audit=dict(pr=pr,receiptRevision=checks['revision'],receipt=sha(manifest),verifiedPrFiles=len(read_json(base/'proof/pr-files.json')),
    privateFiles=checks['checkedFiles'],kit=checks['privateBundle'],rebuild=out,profile=index['profile'],ordinary={k:v for k,v in ordinary.items() if k!='bios'},timed=results,
    inputs={k:{q:val for q,val in v.items() if q in ('bytes','sha256')} for k,v in index['inputs'].items()})
save_json(base/'proof/gate17.json',audit)
print(json.dumps(dict(ordinary=ordinary,timed=results),indent=2))
