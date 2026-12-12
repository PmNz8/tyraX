"""Camera-only extension of the stage 16 tour, identical for both treatments."""
import json
from pathlib import Path
TRIPS=json.loads(Path(__file__).with_name('routes17.json').read_bytes())

def install(units,change):
    ids=[q['id'] for q in TRIPS]
    assert ids==list(range(84,84+len(ids)))
    slots=[]
    for q in TRIPS:slots.append('        {'+', '.join(map(str,q['start']+[q['forward']]))+'},')
    s=units['routes16.hpp'].decode()
    s=change(s,'    I t=0,warm=0;','''    struct Location {double x,z,yaw,pitch,h,speed;};
    static constexpr Location locations[]={
'''+ '\n'.join(slots)+'''
    };
    I t=0,warm=0;''')
    s=change(s,'        p.heading=p.yaw;','''        if(route>=84){
            const auto& spot=locations[route-84];
            p.x=spot.x;p.z=spot.z;p.yaw=spot.yaw;p.pitch=spot.pitch;p.h=spot.h;
            p.fly=spot.h>2;
        }
        p.heading=p.yaw;''')
    s=change(s,'        p.legs=k/90;', '''        if(route>=84)f=locations[route-84].speed;
        p.legs=k/90;''')
    units['routes16.hpp']=s.encode()
    units['game.cpp']=change(units['game.cpp'].decode(),'if(route>83||',f'if(route>{max(ids)}||').encode()
