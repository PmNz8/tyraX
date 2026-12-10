// Diagnostic build only. Expand the current publication with no frustum in separate observer memory.
#include "bridge.cpp"
#include "coverage.hpp"
API void verifyCut(std::int64_t* counters){
    Verifier test{core};
    test.run();
    const auto& a=test.audit;
    std::int64_t data[]={a.cells,a.culled,a.clipped,a.survivors,a.vertices,a.unmatched,
        core.extras[18],core.extras[19],core.extras[20],core.extras[21],core.extras[11],a.baseRound,a.baseNano};
    std::copy_n(data,13,counters);
}
API int closed(Record* out,Tile* scratch,int length){
    core.stream=out;core.output=scratch;core.cam.cap=length;core.cam.all=1;core.m={};
    std::fill_n(core.perLevel,9,0);
    core.pack();
    assert(!core.m.overflow);
    return core.m.sent;
}
