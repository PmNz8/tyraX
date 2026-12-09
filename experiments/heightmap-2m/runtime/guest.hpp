#pragma once
#include "resident.hpp"
namespace h2 {
inline int profile=0,steps=4,logical=384,banks=320;
inline void boot(Tyra::Engine* e){
  using namespace qdvd_game;
  auto& h=s6::h;
  s6::clock.now();h.origin=ticks();
  FILE* cfg=std::fopen("cdrom0:\\H2.CFG;1","r");
  if(!cfg || std::fscanf(cfg,"%d%d%d%d%d%d",&profile,&steps,&logical,&banks,&diagnostics,&pacedSpeed)!=6){
    fail(10);return;
  }
  std::fclose(cfg);
  unsigned start=ticks();
  if(!read(T2m::HM_0_HEIGHTS)){fail(11);return;}
  h.reserved[4]=ticks()-start;
  h.ioBytes=sizeof(T2m::HM_0_HEIGHTS);
  if(profile!=9){
    start=ticks();
    prepare(T2m::HM_0_HEIGHTS);
    h.reserved[5]=ticks()-start;
    Config c;c.steps=steps;c.morph=profile!=1;
    c.logicalTileSlots=logical;c.expandedBufferSlots=banks;
    c.horizonDistance=e->renderer.core.getSettings().getFar();
    start=ticks();
    if(!load(c)){fail(12);return;}
    h.reserved[6]=ticks()-start;
  }
  qdvd_mailbox.bootReady=1;
}
}
namespace s6 {
inline bool profileOff(){return h2::profile==9;}
inline void snapshot(){}
inline void collect(Row& r){
  const auto& m=heightflight::stats();
  r.first=m.firstDraws;r.maxAge=m.maxReadyAge;r.returns=m.returnHits;r.maxReturn=m.maxReturn;
  r.cancel=m.cancelled;r.root=m.rootTicks;r.full=m.fullTris;r.visit=m.visitTicks;r.recycle=m.recycleTicks;
  for(unsigned i=0;i<7;++i)r.cut+=m.coverage[i];
  r.select=m.planTicks;r.prepare=m.prepareTicks;r.service=m.morphTicks;r.submit=m.drawTicks;r.decode=m.nativeTicks;
  r.poll=m.packTicks;r.terrain=m.updateTicks+m.drawTicks;
  r.operation=m.poolFenceTicks;r.flags=m.detailDeferred;r.triangles=m.triangles;r.packages=m.packets;r.records=m.records;
  r.hash=m.cacheMisses;r.transaction=m.nativePrepared;r.job=m.morphUpdates;r.funding=m.packWrites;r.page=m.surfaceRepacks;
  r.live=m.logicalBytes;r.retired=m.bufferBytes;r.generation=m.tileRecycles;r.warm=m.bufferRecycles;r.warmCount=m.poolFences;
  r.top=m.logicalSlots;r.journal=m.bankCount;r.reasons=m.prepareFallbacks;r.scan=m.readinessFallbacks;
  r.progress=m.agedFallbacks;r.tags=m.written;r.io=m.replayFrames;r.crc=m.prepareFailures;
  r.sent=m.planPublications;r.ready=m.activeNodes;r.physical=m.pendingRetries;
  for(int l=0;l<7;++l){r.lod[l]=m.lodTris[l];r.drawn[l]=m.drawn[l];}
}
}
