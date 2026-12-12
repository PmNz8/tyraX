"""Recheck both axes, including unintended orthogonal motion, on held input."""
import argparse
from pathlib import Path
import padcheck17
from playq17 import BASE,NORMAL,OUT,read_json,save


def audit(prior):
    pad=read_json(NORMAL/'results/tables/pad17.json')
    primary=prior.parent/'base/game'
    if not primary.is_dir():primary=prior.parent/'baza/game'
    folders=dict(primaryA=primary,primaryB=prior,confirmationA=BASE,confirmationB=NORMAL)
    table={}
    def one(name,record,log,reference):
        assert padcheck17.analyse(record,log)==reference
        table[name]=dict(log=reference['log'],disc=reference['disc'],**padcheck17.all_axes(record))
    for k,p in folders.items():
        for label,ref in pad['ordinary'][k].items():
            valley=label=='valley'
            fn='valley-pad.json' if valley else 'controller16.json'
            sub='pad-valley' if valley else 'pad-standalone'
            one(k+'-'+label,p/'results'/fn,p/sub/'emulog.txt',ref)
    for k,r in pad['paced'].items():
        if k=='play17-F8':
            assert table['confirmationB-valley']['log']==r['pad']['log']
            continue
        folder=NORMAL/'results/cadence17'/k
        one(k,folder/'controller.json',folder/'emulog.txt',r['pad'])
    assert len(set(q['log'] for q in table.values()))==len(table)
    print('Independent records',len(table),'held',sum(q['checked'] for q in table.values()),
          'different',sum(q['mismatched'] for q in table.values()))
    save(OUT/'axes17.json',table)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('primary',type=Path)
    audit(args.parse_args().primary.resolve())
