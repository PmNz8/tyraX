"""Overlay on the frozen two game translation units. No additional GPU waits."""
from original_overlay import overlay as apply, inject


def overlay(project, outSource):
    apply(project, outSource)
    main = outSource / "src/terrain_game.cpp"
    code = inject(main.read_text(), '#include "qdvd_stats.hpp"', '#include "qdvd_stats.hpp"\n#include "sample.hpp"')
    code = inject(code, "    qdvd_game::enableLong();", """    if(!frame){
      s6::init(engine,limit,bootTicks);
      if(qdvd_game::qdvd_mailbox.state)return;
      previousStall=engine->renderer.core.getStallTotal();loopStart=ticks();
    }""")
    code = inject(code, "qdvd_game::routeIndex(frame);", "(s6::hold?std::min(frame,unsigned(s6::h.turn)):frame);")
    code = inject(code, "qdvd_game::fixedFlight(pose, frame,", "qdvd_game::fixedFlight(pose, routeFrame,")
    code = inject(code, "    cameraPosition = Vec4(pose.eyeX,", """    s6::pose(frame,routeFrame,qdvd_game::epoch);
    float cam[]={pose.eyeX,pose.eyeY,pose.eyeZ,pose.atX,pose.atY,pose.atZ};
    std::memcpy(s6::current->camera,cam,sizeof(cam));
    cameraPosition = Vec4(pose.eyeX,""")
    start = code.index("    if ((frame % (qdvd_game::longRun")
    end = code.index("  }\n  traceUpdate.finish();", start)
    code = code[:start] + code[end:]
    code = inject(code, "  if (measuring && full) beforeEnd = ticks();", """  if(measuring){
    s6::current->recording=engine->renderer.core.getRecordingGeneration();
    s6::current->address=engine->renderer.core.gs.getCurrentFrameBuffer()->address;
    if(engine->renderer.core.getFrameLimit() || !Tyra::Vif1Queue::recordingPipelined())++s6::h.topError;
    s6::probeStart(frame);
  }
  if (measuring && full) beforeEnd = ticks();""")
    code = inject(code, "  qdvd_game::submitted();", """  if(measuring){
    s6::current->ended=s6::clock.now()-s6::current->set;
    s6::probeEnd();
  }
  qdvd_game::submitted();""")
    start = code.index("    qdvd_game::record(frame,")
    end = code.index("    ++frame;", start)
    code = code[:start] + "    s6::finishRow(engine,stapip.core,frame);\n" + code[end:]
    start = code.index("      saveAux(FileUtils::fromCwd(")
    end = code.index("      finished = true;", start)
    code = code[:start] + "      if(!qdvd_game::qdvd_mailbox.state)s6::publish();\n" + code[end:]
    main.write_text(code, newline="\n")
    stage = outSource / "inc/stage2.hpp"
    code = inject(stage.read_text(), "new (std::nothrow) Row[capacity]", "new (std::nothrow) Row[1]")
    stage.write_text(inject(code, "if (limit > capacity)", "if (limit > 12000)"), newline="\n")
    physics = outSource / "src/gen/game_physics.gen.cpp"
    code = inject(physics.read_text(), '#include "qdvd_runtime.hpp"', '''#include "qdvd_runtime.hpp"
#include "arena.inc"
namespace s6 {
bool profileOff(){return qdvd_game::profile==9;}
void snapshot(){
  auto& s=qdvd_game::store;
  if(h.noTerrain)return;
  rangeLow=U(s.pos.get());rangeHigh=rangeLow+16*qdvd_game::totalRecords;
  h.reserved[4]=rangeLow;h.reserved[5]=U(s.colors.get());
  h.reserved[6]=sizeof(s);h.reserved[7]=sizeof(s.slots);
  for(unsigned i=0;i<qdvd_game::maxSlots;++i){
    const auto& a=s.slots[i];
    if(a.state!=qdvd_game::State::Empty)log(0,62,a.id,a.generation,i,(a.start<<4)|a.mask);
  }
}
}''')
    physics.write_text(code, newline="\n")
