"""Use the existing optical PAD driver with the new minimal build name."""
from run17 import WORK,RESULTS,job,disc,read_json
from pathlib import Path
import inspect
import disc_input16 as pad

def run():
    assert not (WORK/'pad-standalone').exists()
    if not (RESULTS/'play17/disc/run.json').is_file():job('candidate','play17','disc')
    disc('candidate')
    code=inspect.getsource(pad.run)
    assert code.count('"minC"')==2
    driver=dict(vars(pad))
    exec(compile(code.replace('"minC"','"play17"'),'<DVD17>','exec'),driver)
    driver['run']('play17')
    r=read_json(RESULTS/'standalone16.json')
    assert not r['hostfs'] and not r['override']
    assert read_json(RESULTS/'play17/build.json')['elf']==r['elf']
    controller=read_json(RESULTS/'controller16.json')
    moving=[s for s in controller['samples'] if s['ok'] and not s['panel'] and s['moved']>0]
    assert any(s['fast'] for s in moving) and r['propPeak']>16
    print('Disc',r['disc'],'ELF',r['elf'],flush=True)
if __name__=='__main__':run()
