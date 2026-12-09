"""Surgical probes over the byte-checked Stage 5 extended overlay."""
from original_overlay import overlay as apply, inject


def overlay(project, outSource):
    apply(project, outSource)
    main = outSource / "src/terrain_game.cpp"
    code = main.read_text()
    code = inject(code, '#include "qdvd_stats.hpp"', '#include "qdvd_stats.hpp"\n#include "guest.hpp"')
    code = inject(code, "    qdvd_game::enableLong();", """    if(!frame){
      s6::init(engine,limit,bootTicks);
      if(qdvd_game::qdvd_mailbox.state)return;
      previousStall=engine->renderer.core.getStallTotal();loopStart=ticks();
    }
    qdvd_game::enableLong();""")
    code = inject(code, "qdvd_game::routeIndex(frame);",
                  "qdvd_game::routeIndex(s6::hold?std::min(frame,unsigned(s6::h.turn)):frame);")
    code = inject(code, "qdvd_game::fixedFlight(pose, frame,", "qdvd_game::fixedFlight(pose, routeFrame,")
    code = inject(code, "    cameraPosition = Vec4(pose.eyeX,",
                  "    s6::pose(frame,routeFrame,qdvd_game::epoch);\n    cameraPosition = Vec4(pose.eyeX,")
    # Keep the cadence separate from the work metric. No RAM polling in the loop.
    start = code.index("    if ((frame % (qdvd_game::longRun")
    end = code.index("  }\n  traceUpdate.finish();", start)
    code = code[:start] + code[end:]
    code = inject(code, "  if (measuring && full) beforeEnd = ticks();", """  if(measuring){
    s6::recording(engine);
    s6::current->beforeEnd=s6::clock.now();
  }
  if (measuring && full) beforeEnd = ticks();""")
    code = inject(code, "  qdvd_game::submitted();", """  if(measuring) s6::current->ended=s6::clock.now();
  qdvd_game::submitted();""")
    code = inject(code, "    if (frame < capacity) samples[frame] = row;",
                  "    s6::finishRow(engine,row.loop,row.stall);\n    if (frame < capacity) samples[frame] = row;")
    start = code.index("      saveAux(FileUtils::fromCwd(")
    end = code.index("      qdvd_game::finish(", start)
    code = code[:start] + code[end:]
    main.write_text(code, newline="\n")
    physics = outSource / "src/gen/game_physics.gen.cpp"
    code = inject(physics.read_text(), '#include "qdvd_runtime.hpp"', '''#include "qdvd_runtime.hpp"
namespace s6 { void snapshot(){
  auto& s=qdvd_game::store;
  h.slots=qdvd_game::maxSlots;h.live=s.live;h.sequence=s.sequence;
  h.activePage=s.disc.active;h.tag0=s.disc.tag[0];h.tag1=s.disc.tag[1];
  h.read=s.disc.reading;h.span=s.disc.span;h.pageSequence=s.disc.sequence;
  for(unsigned i=0;i<h.slots;++i){
    const auto& a=s.slots[i];
    data.slots[i]={U(a.state),a.id,a.mask,a.generation,a.start,a.blocks,a.done,a.loaded,a.stamp,
      a.bag.bboxVersion,a.held,a.state!=qdvd_game::State::Empty && s.cut.isPublished(a.id) && s.find(a.id)==int(i)};
  }
} }''')
    physics.write_text(code, newline="\n")
