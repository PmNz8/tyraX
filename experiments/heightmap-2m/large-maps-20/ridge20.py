"""Focused follow-up. Visit the normal spawn before reusing the ridge inputs.
The diagnostic relocation is excluded from all timing samples. No game changes.
"""
from pathlib import Path
import argparse, sys
import build20
from campaign20 import MOVES, duration, script

def visit(src,trace,previous):
    apply(src,trace,previous)
    p=src/'h5.cpp'
    s=previous.patch(p.read_text(encoding='utf-8'),
        'if(route==29)hunt19::test.start(a);','if(route==29)ride.start(0,10);')
    s=previous.patch(s,'else if(route==29)hunt19::test.control(a,arrival.pending,dt,jump);',
        '''else if(route==29){
            if(k<180){
                a.vx=a.vz=0;
                if(!arrival.pending)ride.step(a,flight20::Stick{},dt,tired19);
            }else if(k==180){
                ride=flight20::Ride{};
                a.previous=NAN;a.admitted=false;
                hunt19::test.start(a);
                jump=true;
            }else hunt19::test.control(a,arrival.pending,dt,jump);
        }''')
    p.write_text(s,encoding='utf-8',newline='\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('area','rush','talon','ini','image'):p.add_argument(arg,type=Path)
    p.add_argument('--kit',type=Path)
    a=p.parse_args()
    a.trace=True
    a.work=a.area/'build/Visit'
    apply=build20.overlay
    build20.overlay=visit
    build20.compile_game(a)
    sys.path.insert(0,str(a.talon.resolve()/'src'))
    import fly19
    fly19.NAME=build20.NAME
    route,opts=MOVES['ridge']
    fly19.run(a.area.resolve(),a.rush.resolve(),a.ini.resolve(),'Visit','ridge',
        f'29 7168 1 {duration(route)+300} 0 0 1 3 10 0',script(route,**opts),a.image.resolve())
