"""Reuse fully emitted colour, UV and position spans on the overflow retry."""
def overlay(units,change):
    text=units['tint17.hpp'].decode()
    text=change(text,'static bool priorHot17;', '''static bool priorHot17,retry17;''')
    units['tint17.hpp']=text.encode()
    text=units['surface.hpp'].decode()
    text=change(text,'valid15=!c.reset&&bank15==bank;', 'retry17=false;valid15=!c.reset&&bank15==bank;')
    # The span key, visible cells, collapse mask, edge fans, previous pass
    # and full write guards still apply. The first pass has not been sent
    # to the GS. Its completed spans already contain *this* step's colours
    # and heights regardless of whether they changed since the last frame.
    text=change(text,'if(valid15&&(!g||!(changed17[slot]', 'if((retry17||(valid15&&(!g||!(changed17[slot]')
    text=change(text,'&&!dirty&&span15.pass==pass15-1', '&&!dirty))&&span15.pass==pass15-1')
    text=change(text,'++pass15;segments17=0;', 'if(!counting){++pass15;segments17=0;}')
    text=change(text,'        valid15=false;', '        if(!counting){retry17=m.overflow!=0;valid15=false;}')
    units['surface.hpp']=text.encode()
