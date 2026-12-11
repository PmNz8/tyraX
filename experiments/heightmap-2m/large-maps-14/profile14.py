"""Separate diagnostic build. Store inclusive order, index and emit cycles and traversal counts in dormant scalar slots."""
from build13 import change
def apply(files):
    s=files["surface.hpp"].decode()
    s=change(s,"    I arithmetic=0;","    I arithmetic=0;\n    U orderTicks=0,indexTicks=0,emitTicks=0,rangesVisited=0,leavesVisited=0,packCalls=0;\n    static U tick14(){U t; asm volatile(\"mfc0 %0,$9\":\"=r\"(t)::\"memory\");return t;}")
    s=change(s,"        cam=c;m={};","        orderTicks=indexTicks=emitTicks=rangesVisited=leavesVisited=packCalls=0;\n        cam=c;m={};")
    s=change(s,"        I tile=counting?0:m.tiles;","        ++leavesVisited;\n        I tile=counting?0:m.tiles;")
    s=change(s,"        H6_SPAN(Emit);","        H6_SPAN(Emit); U beginEmit=tick14();++packCalls;")
    s=change(s,"        if constexpr(!Stats)return;\n        m.packets=", "        emitTicks+=tick14()-beginEmit;\n        if constexpr(!Stats)return;\n        m.packets=")
    files["surface.hpp"]=s.encode()
    b=files["budget.hpp"].decode()
    b=change(b,"        order();indexCosts();","        U t=s.tick14(); order();U u=s.tick14();indexCosts();s.indexTicks+=s.tick14()-u;s.orderTicks+=u-t;")
    files["budget.hpp"]=b.encode()
    files["prefix.hpp"]=change(files["prefix.hpp"].decode(),"    if constexpr(Stats)++s.extras[18];","    ++s.rangesVisited;\n    if constexpr(Stats)++s.extras[18];").encode()
    game=files["game.cpp"].decode()
    game=change(game,"U(s.m.cellTests),U(s.extras[12]),U(s.m.newGrid),U(s.m.changed),U(s.m.edges),",
        "s.orderTicks,s.indexTicks,s.emitTicks,s.rangesVisited,s.leavesVisited,")
    game=change(game,"U(s.m.extra),U(s.m.vertices),","U(s.m.extra),s.packCalls,")
    files["game.cpp"]=game.encode()

