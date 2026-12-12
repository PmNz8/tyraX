"""Use the existing optical PAD driver with the new minimal build name."""
from run17 import WORK,RESULTS,job,disc,read_json
import argparse
import inspect
from shots17 import drain, with_drain, audit
import disc_input16 as pad

def run(realtime=False):
    assert not (WORK/'pad-standalone').exists()
    if not (RESULTS/'play17/disc/run.json').is_file():job('candidate','play17','disc')
    disc('candidate')
    code=inspect.getsource(pad.run)
    assert code.count('"minC"')==2
    # Adapt the isolated driver's shutdown. Do not edit the archived driver.
    code=code.replace('inspect.getsource(input15.run)','with_drain(inspect.getsource(input15.run))')
    code=code.replace('Keyboard=NativeShots','Keyboard=NativeShots, drain=drain')
    assert code.count('with_drain(')==code.count('drain=drain')==1
    def finish(source):
        if realtime:
            assert source.count('"-unlimited",')==1
            source=source.replace('"-unlimited",','')
        return with_drain(source)
    driver=dict(vars(pad),with_drain=finish,drain=drain)
    exec(compile(code.replace('"minC"','"play17"'),'<DVD17>','exec'),driver)
    driver['run']('play17')
    r=read_json(RESULTS/'standalone16.json')
    assert not r['hostfs'] and not r['override']
    assert read_json(RESULTS/'play17/build.json')['elf']==r['elf']
    controller=read_json(RESULTS/'controller16.json')
    assert ('-unlimited' not in controller['command'])==realtime
    moving=[s for s in controller['samples'] if s['ok'] and not s['panel'] and s['moved']>0]
    assert any(s['fast'] for s in moving) and r['propPeak']>16
    frames=audit(RESULTS)['native']
    assert frames['valid']==r['shots'] and not frames['truncated'],frames
    print('Disc',r['disc'],'ELF',r['elf'],flush=True)
if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--realtime',action='store_true',help='Use 100% host pacing during the long ordinary PAD flight.')
    run(args.parse_args().realtime)
