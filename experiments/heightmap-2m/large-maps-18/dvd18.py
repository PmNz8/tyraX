"""Retail-path PCSX2. All keyboard messages target only the new emulator process."""
from paths18 import *
import inspect
import cadence17,disc17,padcheck17,qcheck17,run18,shots17
from score18 import csvfile

ARM='play18'
OUTPUT=RESULTS/'dvd18'
NAMES=('play18-1','play18-2')

def profile(work,arm):
    assert work==WORK and arm==ARM
    b=doc(RESULTS/arm/'disc/run.json')
    image=WORK/'candidate.iso'
    expected=doc(image.with_suffix('.json'))
    assert expected['sha256']==sha(image)==b['disc']
    assert expected['files']['TYRAX.ELF']['sha256']==doc(RESULTS/arm/'build.json')['elf']==b['elf']
    assert not b['hostfs'] and not b['pine'] and '-elf' not in b['flags']
    assert b['speed']['EECycleRate']==b['speed']['EECycleSkip']=='0'
    assert b['speed']['fastCDVD']=='false'
    prev=doc(SOURCE17/'results/drive17.json')['data']['dNew17']['profile']
    assert b['profile']==prev
    return b

def boot():
    run18.job('candidate',ARM,'disc')
    job=profile(WORK,ARM)
    print('Ordinary DVD',job['disc'],job['flags'],flush=True)

def flight():
    boot()
    src=inspect.getsource(disc17.run)
    assert src.count("'play17'")==2
    # Keep the independent 100% pad journey, screenshot drain and shutdown.
    # Only replace the arm name and the media selection for this directory.
    scope=dict(vars(disc17),job=run18.job)
    exec(compile(src.replace('play17','play18'),'<disc18>','exec'),scope)
    scope['run'](True)

def repeat():
    boot()
    cadence17.acquire(NAMES,profile)

def examine():
    data=profile(WORK,ARM)
    OUTPUT.mkdir(exist_ok=True,parents=True)
    env=dict(vars(qcheck17),profile=profile,ARM=ARM,OUT=OUTPUT)
    src=inspect.getsource(qcheck17.paced_long)
    exec(compile(src.replace('paced-long17','paced-long18'),'<long18>','exec'),env)
    env['paced_long']()
    fields={}
    for name in NAMES:
        rows,record=qcheck17.observe(name,data,True)
        csvfile(name,rows,OUTPUT)
        fields[name]=record
        print(name,record['n'],record['late'],record['lost'],record['maxDepth'],record['paced'])
    fields['long']=doc(OUTPUT/'paced-long18.json')
    save(OUTPUT/'session.json',fields)
if __name__=='__main__':
    for job in sys.argv[1:]or ['flight','repeat','examine']:
        {'boot':boot,'flight':flight,'repeat':repeat,'examine':examine}[job]()
