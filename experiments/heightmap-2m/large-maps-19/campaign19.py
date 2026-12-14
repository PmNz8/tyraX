"""One representative regression. Reuse Rush observations instead of running the old programs."""
from pathlib import Path
import argparse,zipfile
from fly19 import run

# Repeat camera, input, start-up, settlement, streaming and worst combined
# loads. The canopy driver is an extension of the earlier, numbered routes.
FULL={
    'standard18':'start-case pad speed20-q1 speed40-q1 border-q1 nw-40-q1 fault relocate revisit',
    'third18':'land-q1 dense-q1 shuttle-q1',
    'woods18':'field-q1 meadow-q1 oak40-q1 flight-q1 tangle-q1 shale-q1 marketspin-q1 downspin-q1 warpturn-q1',
    'canopy18':'wallwood-q1 woodpass-q1 spokes-q1 gables-q1',
}
TERRAIN={'standard18':'pressure speed40-q1 nw-40-q1','woods18':'oak40-q1 marketspin-q1 warpturn-q1'}
EXTRA={
    # Commands, a short return and a forced multi-stop eviction. No respawn time shortcut.
    'eviction':(1340,'26063 3656 38 2 12 20 0 8 543'),
    'return':(5580,'26063 3656 38 2 12 20 0 2 -1'),
    'reserve':(760,'26063 3656 38 5 12 0.3 1 5 -1'),
    'empty':(310,'23213 14465 22 5 12 0 0 0 86'),
    'pass':(520,'19449.5 13324.25 0 10 18 42 1 0 263'),
    'miss':(300,'19449.5 13324.25 0 10 18 55 0 0 64'),
    'ridge':(265,'23189 14401 1 81 4 36 1 0 43'),
    'slope':(525,'24164 7552 4 5 17 42 1 1 -1'),
    'charge':(440,'23168 14464 0 5 14 15 1 7 76'),
}
def plan():
    for parts,group in ((3,FULL),(0,TERRAIN)):
        for arm,cases in group.items():
            for case in cases.split():
                label=case+'_10_1_'+str(parts)
                yield case+('' if parts else '-ground'),arm,label
def jobs(rush):
    with zipfile.ZipFile(rush/'surowe/pomiary18.zip')as samples:
        for name,arm,label in plan():
            line=samples.read('results/'+arm+'/'+label+'/H6.cfg').decode().strip()
            assert line.split()[9]=='0' and sum(map(int,line.split()[3:5]))<=6000
            yield name,line,''
    for name,(n,keys) in EXTRA.items():
        yield name,f'29 7168 1 {n} 0 0 1 3 10 0',keys
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('area','rush','ini','image'):p.add_argument(arg,type=Path)
    p.add_argument('--only',nargs='+')
    opts=p.parse_args()
    root=opts.area.resolve()
    for name,line,keys in jobs(opts.rush):
        if opts.only and name not in opts.only:continue
        case=root/'runs/Talon'/name
        if (case/'H6.done').exists() and (case/'H19.bin').is_file():continue
        print(name,line,flush=True)
        run(root,opts.rush.resolve(),opts.ini.resolve(),'Talon',name,line,keys,opts.image.resolve())
