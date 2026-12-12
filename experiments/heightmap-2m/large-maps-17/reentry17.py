"""Reproduce the short NW follow-up without changing terrain geometry."""
from pathlib import Path
CURVES={'slow':(1,4),'hold4':(2,4),'instant16':(1,0),'instant8':(2,0)}
FIRST=2620
LIMIT=3120
def overlay(units,change,curve,window):
    if window:
        text=units['game.cpp'].decode()
        units['game.cpp']=change(text,'        if(capture&&(photos>1000?',
            f'        if(capture&&k>={FIRST}&&k<{LIMIT}&&(photos>1000?').encode()
    if curve=='off':return
    rate,wait=CURVES[curve]
    units['recover-color17.inc']=Path(__file__).with_name('recover-color17.inc').read_bytes()
    text=units['tint17.hpp'].decode()
    text=change(text,'static B staging17[4225],changed17[Max];',f'''static B staging17[4225],changed17[Max];
#define H17_RATE {rate}
#define H17_HOLD {wait}
static I release17,until17[Max];
static B stored17[Max][5];
static bool priorHot17;''')
    units['tint17.hpp']=text.encode()
    text=units['surface.hpp'].decode()
    text=change(text,'g.id=id;g.stamp=frame;g.ph[0]=0;','g.id=id;g.stamp=frame;g.ph[0]=0;until17[ids[k]]=0;')
    text=change(text,'table.clear();frame=0;','table.clear();frame=0;release17=0;priorHot17=false;')
    text=change(text,'#include "shade17.inc"','#include "recover-color17.inc"\n#include "shade17.inc"')
    units['surface.hpp']=text.encode()
    text=units['morph17.inc'].decode()
    text=change(text,'        bool whole=fresh||g.ph[0]!=p[0]||(inherited&&p[0]<16);','''        B limited[5];
        I previous=g.ph[0];
        const bool hot=frame<=release17;
        if(hot)recovering17(p,limited,previous,edge,slot);
        // Even parent vertices may still change at geometric phase 16.
        bool whole=fresh||previous!=p[0]||(inherited&&(p[0]<16||hot));''')
    # The geometry edge can already be at 16 when the colour edge finishes.
    # After an edge change, refresh all four sides while a cap is active.
    text=change(text,'if(!whole&&g.ph[side]==p[side])continue;',
                     'if(!whole&&!hot&&g.ph[side]==p[side])continue;')
    units['morph17.inc']=text.encode()
    text=units['game.cpp'].decode()
    # The validation-only renderer also exports all pressure and recovery
    # updates. Timed and PAD runs retain their original instrumentation.
    if 'bool witness=detail&&(' in text and 'if(witness){write(validation' in text:
        text=change(text,'bool witness=detail&&(k%detail==0',
            'bool witness=detail&&((H5_VALIDATE&&s.frame<=release17)||k%detail==0')
    units['game.cpp']=change(text,'        Budget{s,p}.submit(true);','        Budget{s,p}.submit(true);\n        s.omitted17();').encode()
