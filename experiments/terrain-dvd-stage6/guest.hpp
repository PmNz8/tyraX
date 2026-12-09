#pragma once
#include <graph.h>
#include <screenshot.h>
#include <kernel.h>
#include "renderer/core/paths/path1/vif1_queue.hpp"
namespace s6 {
alignas(64) inline U pixels[448*448];
extern void snapshot();

inline void init(Tyra::Engine* e, U count, U initTicks){
  using namespace qdvd_game;
  if(count>frames || !diagnostics || !qdvd_mailbox.bootReady){fail(96);return;}
  startLog(count);
  snapshot();
  auto& renderer=e->renderer.core;
  h.initTicks=initTicks;h.bootTicks=qdvd_mailbox.bootTicks;
  h.initRaw=ticks();h.video=U(renderer.getSettings().getVideoMode());
  h.mode=U(renderer.getSettings().getDisplayMode());h.buffers=renderer.gs.getFrameBufferCount();
  h.flags=diagnostics;h.count=count;h.turn=pacedSpeed?1080:1188;
  step=h.step=field*(diagnostics%10);
  hold=diagnostics>=20;shot=diagnostics<10;
  h.headerSize=sizeof(h);h.rowSize=sizeof(Row);h.eventSize=sizeof(BootEvent);
  h.storage=sizeof(data)+sizeof(pixels);
  graph_wait_vsync(); clock.now();
  for(auto& d:h.vblank){
    const T prev=clock.total;
    graph_wait_vsync();d=U(clock.now()-prev);
  }
  h.calibrationEnd=clock.last;
}

inline void recording(Tyra::Engine* e){
  auto& core=e->renderer.core;auto& r=*current;
  r.recording=core.getRecordingGeneration();r.context=core.gs.getRecordingContext();
  r.address=core.gs.getCurrentFrameBuffer()->address;
  r.pipelined=Tyra::Vif1Queue::recordingPipelined();
  r.limiter=core.getFrameLimit();
}

// Same flip as the frozen library. Stamp the target before its context rotates.
extern "C" void __real__ZN4Tyra14RendererCoreGS11flipBuffersEbb(Tyra::RendererCoreGS*,bool,bool);
extern "C" void __wrap__ZN4Tyra14RendererCoreGS11flipBuffersEbb(Tyra::RendererCoreGS* gs,bool throttle,bool synthetic){
  Row* r=current;
  if(r){
    r->presentContext=gs->getRecordingContext();
    r->presentAddress=gs->getCurrentFrameBuffer()->address;
    ++r->flips;r->flipIn=clock.now();
  }
  __real__ZN4Tyra14RendererCoreGS11flipBuffersEbb(gs,throttle,synthetic);
  if(r){r->flipOut=clock.now();r->previousReal=gs->getPreviousRealFrameBuffer()->address;}
}

inline void capture(Tyra::Engine* e,Row& r){
  auto& core=e->renderer.core;
  core.synchronizeFrame(); // existing diagnostic capture only
  auto* fb=core.gs.getPreviousRealFrameBuffer();
  if(!fb || fb->width!=448 || fb->height!=448 || fb->psm!=0){qdvd_game::fail(97);return;}
  h.width=fb->width;h.height=fb->height;h.psm=fb->psm;h.gsAddress=fb->address;
  h.readGeneration=core.getRecordingGeneration();h.readContext=r.presentContext;
  core.sync.align2D();
  if(step>=field*2)until(r.due+shift+(step==field*2?27:42)*ms);
  r.readStart=clock.now();
  // Two transfers below the GIF loop limit, straight to aligned EE memory.
  for(U y=0;y<448;y+=224){
    if(!ps2_screenshot(pixels+y*448,fb->address/64,0,y,448,224,fb->psm)){
      qdvd_game::fail(98);return;
    }
  }
  r.readEnd=clock.now();h.pixels=sizeof(pixels);
}
inline void finishRow(Tyra::Engine* e,U loop,U stall){
  Row& r=*current;r.sequence=Tyra::Vif1Queue::lastSequence();
  r.loop=loop;r.stall=stall;r.planner=planner_counts::frame;
  if(shot && r.iteration==h.turn)capture(e,r);
  r.done=clock.now();++h.rowCount;current=nullptr;
}
inline void append(unsigned char* base,U& bytes){
  h.maxGap=clock.gap;h.wraps=clock.wraps;h.traceBytes=bytes;h.extraBytes=sizeof(data);
  const U footer[]={0x36584451u,bytes,sizeof(data),h.pixels};
  auto add=[&](const void* src,U n){std::memcpy(base+bytes,src,n);bytes+=n;};
  add(&data,sizeof(data));add(pixels,h.pixels);add(footer,sizeof(footer));
}
} // namespace s6
