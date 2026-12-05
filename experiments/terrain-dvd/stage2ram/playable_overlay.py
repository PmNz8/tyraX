"""Sample the normally controlled user configuration every 64 displayed frames."""
from original_overlay import overlay as apply,inject

def overlay(project,outSource):
    apply(project,outSource)
    main=outSource/"src/terrain_game.cpp"
    text=main.read_text()
    include='#include "qdvd_stats.hpp"'
    declaration="""
extern "C" { volatile unsigned qfree_mailbox[4]={0x32465251u,0,0,0}; }
struct QFreeSample {unsigned frame,ee,gs,minEE,stage,bags,reads,pubs,records;};
static QFreeSample qfree_rows[32]{};
static unsigned qfree_min=32*1024*1024;
"""
    text=inject(text,include,include+"\n"+declaration)
    anchor="  qdvd_game::submitted();"
    sample="""
  const unsigned qf=qdvd_game::epoch;
  if (qf && (qf%64u)==0 && qf<=2048) {
    auto& qr=qfree_rows[qf/64u-1];
    const unsigned ee=static_cast<unsigned>(engine->info.getAvailableRAM()*1048576.0f);
    qfree_min=std::min(qfree_min,ee);
    const auto& mb=qdvd_game::qdvd_mailbox;
    qr={qf,ee,static_cast<unsigned>(engine->renderer.core.gs.vram.getFreeSpaceInMB()*1048576.0f),
        qfree_min,mb.stage,qdvd_game::current.bags,mb.reads,mb.publications,qdvd_game::current.records};
    if(qf==2048){qfree_mailbox[2]=sizeof(qfree_rows);
      qfree_mailbox[3]=reinterpret_cast<unsigned>(qfree_rows);
      asm volatile("":::"memory");qfree_mailbox[1]=1;}
  }
"""
    main.write_text(inject(text,anchor,anchor+sample))
