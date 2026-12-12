"""Screen deferred upward movement of reusable terrain streams on binding cuts.

The first traversal keeps lower moves and stationary spans. It records
higher moves in the opposite order and leaves all new output unwritten.
Only after both directions are complete may a new triangle replace any
source data. The tie to the current bank, cut, height and tint holds.
"""
from pathlib import Path


def overlay(units,change):
    units['rear17.inc']=(Path(__file__).parent/'rear17.inc').read_bytes()
    text=units['tint17.hpp'].decode()
    text=change(text,'#include "shift17.inc"','#include "shift17.inc"\n#include "rear17.inc"')
    units['tint17.hpp']=text.encode()
    s=units['surface.hpp'].decode()
    # Use the same height correction and output loops in both paths.
    contact=s[s.index('        const bool direct=tile!=0'):s.index('#if H10_FLAGS & 128\n        const I index=')]
    raster=s[s.index('        bool grain=!counting'):s.index('#if H10_FLAGS & 128\n        if(full)last.count=')]
    assert 'H6_SPAN(SimpleFace)' in raster and 't.grid' in contact
    s=change(s,'        if(!counting){++pass15;segments17=0;}', '''        if(!counting){++pass15;segments17=0;}
        plan17=!counting&&valid15&&take<n&&cam.cap==7168;
        low17=priorEnd17=0; high17=limit17;''')
    s=change(s,'&&span15.count&&span15.offset>=start15&&start15+span15.count<=cam.cap){', '''&&span15.count&&start15+span15.count<=cam.cap&&
                  (plan17?span15.offset>=priorEnd17:span15.offset>=start15)){
                if(plan17)priorEnd17=span15.offset+span15.count;
                if(span15.offset<start15){
                    assert(low17<high17);
                    later17[--high17]={span15.offset,span15.count,std::int16_t(e<=H17_NEAR),std::uint16_t(start15)};
                    span15.offset=start15;
                }''')
    s=change(s,'            span15={key15,shape15,pass15,std::uint16_t(start15),0};', '''            span15={key15,shape15,pass15,std::uint16_t(start15),0};
            if(plan17){
                I width=spanSize17(visibleCells,w,east,north,south);
                assert(start15+width<=cam.cap);
                if(!width)return;
                assert(low17<high17);
                later17[low17++]={key15,shape15,std::int16_t(slot),std::uint16_t(start15)};
                span15.count=std::uint16_t(width);
                m.sent+=width;
                if(e<=H17_NEAR)note17(start15,m.sent);
                return;
            }''')
    s=change(s,'        if(!counting){retry17=m.overflow', '''        if(plan17)complete17();
        if(!counting){retry17=m.overflow''')
    # No deferred draw touches the retained contact record (index zero).
    s=change(s,'    void pack(){','''    __attribute__((noinline)) void complete17(){
        for(I r=high17;r<limit17;++r){
            auto& d=later17[r];
            I a=3*d.key,b=3*d.dest,c=3*d.shape;
            reverse17(stream,a,b,c);
            reverse17(paint17,a,b,c);
            if(d.slot)reverse17(coords17,a,b,c);
        }
        const I end=m.sent;
        for(I r=0;r<low17;++r){
            auto& d=later17[r];
            I e=d.key>>24,i=(d.key>>12)&4095,j=d.key&4095;
            I s=1<<e,X=i*s*4,Z=j*s*4;
            int slot=d.slot,tile=1;
            const U visibleCells=d.shape&65535,collapse=(d.shape>>16)&15;
            I w=1+int(d.shape>>20&1),east=1+int(d.shape>>21&1);
            I north=1+int(d.shape>>22&1),south=1+int(d.shape>>23&1);
            const I row=slot<0?129:9;
            const float* h=slot<0?base+4*(j*129+i):
                grids[slot].h.data()+4*((j&1)*9+(i&1));
            auto& t=output[1];
            m.sent=d.dest;
'''+contact+raster+'''
#if H5_VALIDATE
            assert(m.sent==d.dest+spanSize17(visibleCells,w,east,north,south));
#endif
        }
        m.sent=end;
    }
    void pack(){''')
    units['surface.hpp']=s.encode()


def growth(units,change):
    """Keep the original emit path. Use the extra path only on growing cuts."""
    original=units['surface.hpp'].decode()
    overlay(units,change)
    newer=units['surface.hpp'].decode()
    s=original
    # In a binding indexed cut the prefix pass has already certified the
    # final triangle count. The first, possibly overflowing, pass has not.
    t=units['budget.hpp'].decode()
    units['budget.hpp']=change(t,'s.pack();assert(!s.m.overflow&&s.m.sent==delta[lo]);',
        's.pack(delta[lo]);assert(!s.m.overflow&&s.m.sent==delta[lo]);').encode()
    units['rear17.inc']=change(units['rear17.inc'].decode(),
        'static bool plan17;','static I lastSent17;').encode()
    # Use the same recursive walk, order, inclusion tests, contact and spans.
    # This alternative only queues writes. No raster loop on the first pass.
    section=newer[newer.index('    void emit('):newer.index('        bool grain=!counting')]
    assert section.count('emit(')==2
    section=section.replace('emit(','stage17(')
    section=change(section,'        if constexpr(Stats)++extras[18];',
                   '        constexpr bool plan17=true;\n        if constexpr(Stats)++extras[18];')
    section=change(section,'        const float* heights=direct?h:t.grid;\n        I pitch=direct?row:5;\n','')
    # Non-contact patches are reconstructed once in complete17.
    section=change(section,'        const bool direct=tile!=0 && !collapse;', '        const bool direct=tile!=0;')
    section+='    }\n'+newer[newer.index('    __attribute__((noinline)) void complete17()'):newer.index('    void pack(){')]
    loop=original[original.index('        for(I i=std::max(cam.u/1024'):original.index('        if(!counting){retry17=m.overflow')]
    assert loop.count('emit(')==1
    section+='''    __attribute__((noinline)) void rising17(){
        low17=priorEnd17=0;high17=limit17;
'''+loop.replace('emit(','stage17(')+'''        complete17();
    }
'''
    s=change(s,'    void pack(){',section+'    void pack(I expected=0){')
    s=change(s,loop,'''        if(valid15&&!counting&&cam.cap==7168&&take<n&&expected>lastSent17)rising17();
        else{
'''+loop+'''        }
        if(!counting&&!m.overflow)lastSent17=m.sent;
''')
    units['surface.hpp']=s.encode()


def inline_growth(units,change):
    """Control the new call boundaries observed in the EE symbol files."""
    growth(units,change)
    for name,prefix in [('surface.hpp','I adjacentSlot(I owner'),
                        ('detail17.inc','void set(const B* kinds'),
                        ('detail17.inc','static void note17(I start'),
                        ('shade17.inc','const Tint17* patch17(Tint17* tmp'),
                        ('numbers.hpp','static float addRN(float a'),
                        ('tint17.hpp','static inline void row17(Tint17* d')]:
        flags='__attribute__((always_inline)) '
        if prefix.startswith('static ') and 'inline' not in prefix:flags+='inline '
        units[name]=change(units[name].decode(),prefix,flags+prefix).encode()
