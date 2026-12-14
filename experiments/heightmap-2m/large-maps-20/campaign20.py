"""One optical regression and selected manoeuvres against the unmodified Talon references."""
import argparse, sys, zipfile
from pathlib import Path
from build20 import NAME

# Episodes use seconds of active game time expressed in 60000/1001 steps.
# Each leg holds keys (1 thrust, 2 flare, 4 Triangle, 8 Cross, 16 prompted tap)
# and four stick axes followed by R1-L1. Edge buttons act on the first step.
def leg(n,keys=0,roll=0,pull=0,pan=0,tilt=0,trim=0):
    return (n,keys,roll,pull,pan,tilt,trim)
def script(route,x=19449.5,z=13324.25,yaw=0,height=10,speed=0,energy=72,spread=4,zoom=.45,mass=.92,sink=34):
    return ' '.join(map(str,(x,z,yaw,height,speed,energy,spread,zoom,mass,sink)))+'\n'+'\n'.join(
        ' '.join(map(str,leg(*command))) for command in route)

# Same two opportunities as the DVD smoke route, with fixed Cross edges.
TOWN=[(16,),(314,1),(46,9),(20,1,1,-1),(120,1,0,-1),(65,0,0,-1),
      (55,8,0,-1),(205,4),(80,0,0,-1),(144,5,0,1),(78,0,0,0,.8),(148,2)]
DROP=[(35,1),(212,1,0,-1),(78,0,.62),(95,0,-.8,1),(82,0,0,0,1),(130,2)]
MOVES={
    'town':(TOWN,{}),
    'power':([(735,1),(1910,)],{}),
    'dive':([(50,1),(212,0,0,-1),(130,0,0,1),(75,),(110,0,.9),(120,2)],
            dict(x=23168,z=14464,height=92,speed=32)),
    'ridge':(DROP,dict(x=18752,z=12649,yaw=48,height=92,speed=37)),
    'slope':(DROP,dict(x=24164,z=7552,yaw=178,height=88,speed=36)),
    'summit':(DROP,dict(x=31291,z=7734,yaw=244.4,height=93,speed=36)),
    'village':([(25,1,0,0,0,1),(57,1,0,0,.26),(48,1,0,0,-.42),(22,1,0,0,.25),(86,1)],
               dict(x=19060,z=13115,yaw=14,height=92,speed=38)),
    'cliff':([(220,1,1,0,1),(164,0,-1),(92,2),(156,0),(118,5),(140,2)],
             dict(x=639,z=512,yaw=109,height=5)),
    'rim':([(55,1),(140,1,1),(142,1,1,0,1),(167,),(165,2)],
           dict(x=28,z=722,yaw=180,speed=37)),
    'empty':([(86,),(45,8),(153,1)],dict(x=23213,z=14465,yaw=22,height=5,energy=0)),
    'rest':([(180,1),(128,4),(70,2,1,-1),(150,),(64,5),(158,1)],
            dict(x=26063,z=3656,yaw=38,height=5,energy=.3,speed=20)),
    'miss':([(64,),(24,8),(62,1,0,0,-.6,.32,1),(80,0,0,0,0,0,-1),(137,2)],{}),
}

def duration(route):
    return sum(c[0] for c in route)

def jobs(rush,plan):
    with zipfile.ZipFile(rush/'surowe/pomiary18.zip')as samples:
        for name,arm,label in plan():
            line=samples.read('results/'+arm+'/'+label+'/H6.cfg').decode().strip()
            assert line.split()[9]=='0' and sum(map(int,line.split()[3:5]))<=5100
            yield name,line,''
    for name,(route,opts) in MOVES.items():
        yield name,f'29 7168 1 {duration(route)+110} 0 0 1 3 10 0',script(route,**opts)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('area','rush','talon','ini','image'):p.add_argument(arg,type=Path)
    p.add_argument('--only',nargs='+')
    opts=p.parse_args()
    root=opts.area.resolve()
    sys.path.insert(0,str(opts.talon.resolve()/'src'))
    import campaign19,fly19
    fly19.NAME=NAME
    for name,line,keys in jobs(opts.rush,campaign19.plan):
        if opts.only and name not in opts.only:continue
        case=root/'runs/Kestrel'/name
        if (case/'H6.done').exists() and (case/'H19.bin').is_file():continue
        fly19.run(root,opts.rush.resolve(),opts.ini.resolve(),'Kestrel',name,line,keys,opts.image.resolve())
