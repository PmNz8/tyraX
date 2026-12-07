"""Use the Stage 2 frames and keep only sparse cache/RAM rows after frame end."""
from original_overlay import overlay as apply,inject

def overlay(project,outSource):
    apply(project,outSource)
    main=outSource/"src/terrain_game.cpp"
    txt=main.read_text()
    txt=inject(txt,'#include "qdvd_stats.hpp"','#include "qdvd_stats.hpp"\n#include "qcache.hpp"')
    txt=inject(txt,"    qdvd_game::enableLong();","    qdvd_game::enableLong();\n    qcache::start(stapip.core,frame,limit);")
    lo=txt.index("    qdvd_game::record(frame,")
    hi=txt.index("    ++frame;",lo)
    txt=txt[:lo]+"    qcache::finish(stapip.core,frame,limit,row.loop,engine);\n"+txt[hi:]
    lo=txt.index("      saveAux(FileUtils::fromCwd(")
    hi=txt.index("      finished = true;",lo)
    txt=txt[:lo]+"      qdvd_game::qdvd_mailbox.state=1;\n"+txt[hi:]
    main.write_text(txt)
    stage=outSource/"inc/stage2.hpp"
    stage.write_text(inject(stage.read_text(),"new (std::nothrow) Row[capacity]","new (std::nothrow) Row[1]"))
    physics=outSource/"src/gen/game_physics.gen.cpp"; txt=physics.read_text()
    txt=inject(txt,'#include "qdvd_runtime.hpp"','#include "qdvd_runtime.hpp"\n#include "arena.inc"\nextern "C" void qcache_set_range(const void*,unsigned);')
    txt=inject(txt,"  qdvd_game::render(engine,","  qcache_set_range(qdvd_game::store.pos.get(),qdvd_game::totalRecords);\n  qdvd_game::render(engine,")
    physics.write_text(txt)
