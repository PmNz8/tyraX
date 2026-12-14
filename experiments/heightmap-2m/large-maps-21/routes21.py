"""Fixed AGL pairs, real control inputs, and a short selection of optical regressions."""
from pathlib import Path
import argparse
import sys
import shutil
import build21

VIEWS={'forest':(31291,7734,195),'village':(19106,13137,40),'slope':(24164,7552,178)}
# Starting from hover. Straight ahead, look down into the canopy, reverse
# through the centre, then return to the unobstructed forward view.
SWEEP=[(72,),(78,0,0,0,0,.58),(90,0,0,0,1,.6),(151,0,0,0,-1,.86),(89,)]
def views(levels,parts=(3,0)):
    for site,(x,z,yaw) in VIEWS.items():
        for h in levels:
            for part in parts:
                yield f'{site}{h}'+('-ground' if not part else ''),SWEEP,dict(x=x,z=z,yaw=yaw,height=h),part

HUNT=[(120,),(35,8),(50,8)]
BIRDS={
    'gull':dict(x=21285.76,z=14125.26,height=196.73,yaw=118.4,energy=41),
    'raven':dict(x=21210.8,z=14289.94,height=199.31,yaw=-63.3,energy=41),
}

PILOT=[(60,1),(960,1,0,1,0,0,1),(327,1),(130,1,0,0,.68,.71),(120,1,0,0,-1,.86),(123,1),(580,0,0,-1),(260,4),(92,0,0,-1),(122,5,0,.95),(150,2)]
SNOW=[(105,1),(125,1,0,0,-.8,.65),(265,1,0,1,1,.95),(90,1,0,0,0,.4),(155,1,0,-1)]
MOUNTAIN=dict(x=16374,z=14272,yaw=180,speed=40)
RIDGE=[(120,1,0,0,0,.68),(124,1,0,0,1,.95),(143,1,0,0,-1,.69),(90,1),
       (800,0,0,-1),(260,4)]
HISTORY={'speed40-q1':'12 7168 1 1407 180 0 1 3 10 0',
         'speed40-q1-ground':'12 7168 1 1407 180 0 1 0 10 0',
         'wallwood-q1':'161 7168 1 870 0 0 1 3 10 0',
         'spokes-q1':'156 7168 1 870 0 0 1 3 10 0'}

def flights(moves):
    yield 'pilot',PILOT,{}
    yield 'snow256',SNOW,dict(MOUNTAIN,height=256)
    yield 'ridge256',RIDGE,dict(x=18752,z=12649,yaw=48,speed=39,height=256)
    yield 'rim256',moves['rim'][0],dict(moves['rim'][1],height=256)
    for name in ('town','rest','empty','miss'):
        yield name,*moves[name]
    for name,options in BIRDS.items():
        yield name,HUNT,options

def cases(moves,baseline):
    # The reference executable is the retained PR #28 position-look diagnostic.
    yield from views([96] if baseline else [96,176,256])
    if baseline:
        for part in (3,0):
            yield 'snow96'+('' if part else '-ground'),SNOW,dict(MOUNTAIN,height=96),part
        return
    for name,legs,options in flights(moves):
        yield name,legs,options,3
        if name in ('pilot','snow256','ridge256'):
            yield name+'-ground',legs,options,0

def pictures(baseline):
    for name,legs,opts,_ in views([96 if baseline else 256],(3,)):
        yield name+'-frame',legs[:2],opts,12,16
    if not baseline:
        yield 'pilot-film',PILOT,{},4,48
        yield 'raven-film',HUNT,BIRDS['raven'],4,0

def run(a):
    sys.path[:0]=[str(a.kestrel/'src'),str(a.talon/'src')]
    from campaign20 import MOVES, duration, script
    import fly19,build20
    arm='Kestrel' if a.reference else 'Cirrus'
    fly19.NAME=build20.NAME if a.reference else build21.NAME
    if a.reference:
        dest=a.area/'build'/arm/(build20.NAME+'.elf')
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            shutil.copyfile(a.reference,dest)
    def job(key,cfg,keys=''):
        if a.only and key not in a.only:return
        dest=a.area/'runs'/arm/key
        if (dest/'H6.done').exists() and (dest/'H19.bin').is_file():
            assert (dest/'H6.cfg').read_text().strip()==cfg,key
            if keys:assert (dest/'T19.cfg').read_text().strip()==keys.strip(),key
            return
        fly19.run(a.area,a.rush,a.ini,arm,key,cfg,keys,a.image)
    if a.media:
        for name,legs,opts,shots,detail in pictures(a.reference):
            job(name,f'29 7168 1 {duration(legs)+110} 0 {detail} 1 3 10 {shots}',script(legs,**opts))
        return
    for name,legs,opts,part in cases(MOVES,a.reference):
        job(name,f'29 7168 1 {duration(legs)+110} 0 0 1 {part} 10 0',script(legs,**opts))
    if not a.reference:
        for name,cfg in HISTORY.items():job(name,cfg)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('area','rush','talon','kestrel','ini','image'):
        p.add_argument(arg,type=lambda s:Path(s).resolve())
    p.add_argument('--reference',type=Path,help='existing Kestrel diagnostic ELF')
    p.add_argument('--only',nargs='+')
    p.add_argument('--media',action='store_true',help='separate, untimed GS and geometry captures')
    run(p.parse_args())
