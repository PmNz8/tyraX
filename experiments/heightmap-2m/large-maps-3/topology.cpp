// Diagnostic build only. Expand the current publication with no frustum in separate observer memory.
#include "bridge.cpp"
API int closed(Record* out,Tile* scratch,int length){
    core.stream=out;core.output=scratch;core.cam.cap=length;core.cam.all=1;core.m={};
    std::fill_n(core.perLevel,9,0);
    core.pack();
    assert(!core.m.overflow);
    return core.m.sent;
}
