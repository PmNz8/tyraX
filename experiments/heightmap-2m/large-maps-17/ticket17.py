"""Pass already classified post-budget leaf inputs to the delayed renderer."""
from rise17 import inline_growth


def overlay(units,change):
    inline_growth(units,change)
    r=units['rear17.inc'].decode()
    r=change(r,'static I lastSent17;', '''// First and end are positions in the prefix order. A retained tile has
// first <= take < end. The same dyadic order feeds both traversals.
struct Input17 {
    U key;
    std::uint16_t mask;
    B first,last;
    std::int16_t slot;
    B when[4];
    std::uint16_t center;
};
static_assert(sizeof(Input17)==16);
static Input17 inputs17[limit17];
static I entered17;''')
    units['rear17.inc']=r.encode()
    t=units['prefix.hpp'].decode()
    t=change(t,'    H6_SPAN(IndexBuild);','    H6_SPAN(IndexBuild);\n    entered17=0;')
    t=change(t,'if(mask){\n        const bool full=mask==65535;', '''    // Retain zero masks too. The contact tile can be fully hidden.
    // The total number of visited ranges is bounded by the roots plus
    // four children per expansion, including the rejected ranges.
    assert(entered17<limit17);
    Input17& item=inputs17[entered17++];
    item.key=code(e,i,j);item.mask=std::uint16_t(mask);
    item.first=B(first);item.last=B(end);item.slot=std::int16_t(slot);
    std::memset(item.when,255,4);item.center=0;
    if(mask){
        const bool full=mask==65535;''')
    t=change(t,'        add(first,end,full?32:2*__builtin_popcount(mask));',
             '        item.center=full?32:2*__builtin_popcount(mask);\n        add(first,end,item.center);')
    t=change(t,'''                if(other>=0)add(std::max(first,1+I(s.rank[s.remap[other]])),end,
                                full?4:__builtin_popcount(bits));''','''                if(other>=0){
                    I at=1+int(s.rank[s.remap[other]]);
                    item.when[side]=B(at);
                    add(std::max(first,at),end,full?4:__builtin_popcount(bits));
                }''')
    units['prefix.hpp']=t.encode()
    s=units['surface.hpp'].decode()
    start=s.index('    void stage17(')
    stop=s.index('        unsigned collapse=0;',start)
    s=s[:start]+'''    inline void stage17(const Input17& item){
        constexpr bool plan17=true;
        const I e=item.key>>24,i=(item.key>>12)&4095,j=item.key&4095;
        const I slot=item.slot,s=1<<e,X=i*s*4,Z=j*s*4;
        const U visibleCells=item.mask;
        const Grid* g=slot>=0?&grids[slot]:nullptr;
        bool contact=!captured&&X<=cam.x&&cam.x<=X+4*s&&Z<=cam.z&&cam.z<=Z+4*s;
        ++m.tiles;
        if(!visibleCells&&!contact)return;
        I tile=contact?0:1;
        captured|=contact;
        auto& t=output[tile];
        const I row=slot<0?129:9;
        const float* h=slot<0?base+4*(j*129+i):g->h.data()+4*((j&1)*9+(i&1));
        if(contact){ t.x=float(X);t.z=float(Z);t.s=float(s);t.aux=0; }
        // An edge with zero visible cells has no emitted fan.
        const I w=1+(item.when[0]<=take),east=1+(item.when[1]<=take);
        const I north=1+(item.when[2]<=take),south=1+(item.when[3]<=take);
'''+s[stop:]
    start=s.index('    inline void stage17(')
    stop=s.index('    __attribute__((noinline)) void complete17()',start)
    queue=s[start:stop]
    queue=change(queue,'I width=spanSize17(visibleCells,w,east,north,south);',
          'I width=(w|east|north|south)==1?item.center:spanSize17(visibleCells,w,east,north,south);')
    s=s[:start]+queue+s[stop:]
    first=s.index('        for(I i=std::max(cam.u/1024',s.index('    __attribute__((noinline)) void rising17()'))
    s=s[:first]+'''        for(I ix=0;ix<entered17;++ix){
            const auto& item=inputs17[ix];
            if(item.first<=take&&take<item.last)stage17(item);
        }
'''+s[s.index('        complete17();',first):]
    s=change(s,'        if(valid15&&!counting&&cam.cap==7168&&take<n&&expected>lastSent17)rising17();',
             '''        if(valid15&&!counting&&cam.cap==7168&&take<n&&expected>0){
            rising17();
            assert(m.sent==expected && captured);
        }''')
    s=change(s,'        if(!counting&&!m.overflow)lastSent17=m.sent;\n','')
    units['surface.hpp']=s.encode()
