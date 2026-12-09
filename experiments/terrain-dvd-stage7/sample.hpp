#pragma once
#include <malloc.h>
#include <graph.h>
#include <screenshot.h>
#include "renderer/core/paths/path1/vif1_queue.hpp"
#include "renderer/3d/pipeline/static/core/stapip_crossing.hpp"
extern "C" unsigned __malloc_max_total_mem;
namespace s6 {
using namespace Tyra;
inline U rangeLow=0,rangeHigh=0;
inline bool inside(U p){return p>=rangeLow && p<rangeHigh;}
template<class V> U reserved(const V& v){return v.capacity()*sizeof(typename V::value_type);}
extern void snapshot();
extern void arena(U*);
inline void memory(StaPipCore& c,Engine* engine,U f){
  if(h.mem>=memoryCap){++h.lost;return;}
  const U start=ticks7();
  auto& rec=memories[h.mem++];rec.frame=f;
  rec.ram=U(engine->info.getAvailableRAM()*1048576.0f);
  rec.high=__malloc_max_total_mem;rec.stack=stackPeak;
  if(!h.noTerrain)arena(&rec.active);
  // CACHE_BODY
  const auto a=mallinfo();rec.heap=a.uordblks;rec.free=a.fordblks;
  rec.ticks=ticks7()-start;
}
inline void init(Engine* e,U count,U boot){
  using namespace qdvd_game;
  h.magic=0x37584451;h.count=count;h.boot=boot;h.stride=sizeof(Row);
  h.noTerrain=profileOff();h.full=unsigned(diagnostics/100)%10;
  h.turn=pacedSpeed==40?1080:1188;h.fields=diagnostics%10;step=field*h.fields;
  hold=(diagnostics/10)%10==2;
  h.captures=(diagnostics/10)%10==3?(terrain_stage2::cfg.route==1?2:5):0;
  if(!count || count>12000 || !step || (!h.noTerrain && !qdvd_mailbox.bootReady)){fail(96);return;}
  h.video=U(e->renderer.core.getSettings().getVideoMode());
  h.mode=U(e->renderer.core.getSettings().getDisplayMode());h.buffers=e->renderer.core.gs.getFrameBufferCount();
  h.ramStart=U(e->info.getAvailableRAM()*1048576.f);
  eventCap=(h.full?7*count:count/2)+768;
  memoryCap=count/32+40;h.memSize=sizeof(Memory);
  h.pixels=h.captures*448*448*4;
  h.probe=probeBytes(count);
  h.size=sizeof(h)+count*sizeof(Row)+eventCap*sizeof(Event)+memoryCap*sizeof(Memory)+h.pixels+h.probe+64;
  blob=(unsigned char*)std::calloc(1,h.size);
  if(!blob){fail(92);return;}
  rows=(Row*)(blob+sizeof(h));
  memories=(Memory*)(rows+count);
  events=(Event*)(memories+memoryCap);
  pixels=(U*)((U(events+eventCap)+63)&~63u);
  h.reserved[0]=U(pixels)-U(blob);
  probeInit((unsigned char*)pixels+h.pixels,count);
  qdvd_game::capacity=count;
  snapshot();
  graph_wait_vsync(); clock.now();
  for(auto& d:h.blank){const T prev=clock.total;graph_wait_vsync();d=U(clock.now()-prev);}
  h.initialized=clock.last;
}
extern "C" void __real__ZN4Tyra14RendererCoreGS11flipBuffersEbb(RendererCoreGS*,bool,bool);
extern "C" void __wrap__ZN4Tyra14RendererCoreGS11flipBuffersEbb(RendererCoreGS* gs,bool a,bool b){
  if(current){current->present=gs->getCurrentFrameBuffer()->address;++current->flips;}
  __real__ZN4Tyra14RendererCoreGS11flipBuffersEbb(gs,a,b);
}
inline void finishRow(Engine* e,StaPipCore& c,U f){
  using namespace qdvd_game;
  auto& r=*s6::current;
  auto& q=qdvd_game::current;auto& pl=planner_counts::frame;auto& row=terrain_stage2::row;
  r.loop=row.loop;r.end=row.end;r.stall=row.stall;
  r.select=q.select;r.prepare=q.prepare;r.service=pl.service;r.submit=q.submit;r.decode=q.decode;
  r.operation=pl.maxOperation;r.flags=!!pl.deferred+2*!!pl.abandoned+4*!!pl.continued+8*!!pl.invalidations+16*!!pl.reused+
    32*!!q.overGeom+64*!!q.cancels+128*!!q.cacheHits+256*!!q.realReads+512*!!pl.hits+1024*!!pl.misses;
  r.scan=(pl.queries<<16)|(pl.atoms<<8)|pl.steps;
  r.progress=(q.geometryDone<<24)|(q.queue<<16)|(q.denied<<8)|q.ready;
  r.triangles=row.submitted[0];r.packages=row.submitted[1];r.records=q.records;
  r.hash=q.drawHash;r.transaction=q.cutHash;r.live=q.liveBytes;r.retired=q.retiredBytes;
  r.sequence=Vif1Queue::lastSequence(); r.heapHigh=__malloc_max_total_mem;
  r.io=q.ioTicks;r.crc=qdvd_mailbox.crcFailures;r.sent=q.usedBytes;
  ++h.frameCount;
  if(h.captures && (terrain_stage2::cfg.route==1?(f==1188 || f==1980):
       (f==1088 || f==1092 || f==1096 || f==1104 || f==1696))){
    auto& core=e->renderer.core;
    core.synchronizeFrame();
    auto* fb=core.gs.getPreviousRealFrameBuffer();
    if(!fb || fb->width!=448 || fb->height!=448 || fb->psm!=0 || fb->address!=r.address ||
        r.present!=r.address || core.getRecordingGeneration()!=r.recording){fail(97);return;}
    core.sync.align2D();
    U* p=pixels+448*448*h.reserved[1]++;
    r.read0=U(clock.now()-r.set);
    for(U y=0;y<448;y+=224)if(!ps2_screenshot(p+y*448,fb->address/64,0,y,448,224,fb->psm)){fail(98);return;}
    r.read1=U(clock.now()-r.set);
  }
  if(!(f%32) || f+1==h.count || (f+4>=h.turn && f<h.turn+8) || (f%3660==3659))memory(c,e,f);
  clock.now();s6::current=nullptr;
}
inline void publish(){
  h.wraps=clock.wraps;h.maxGap=clock.gap;h.maxHeap=__malloc_max_total_mem;
  h.reserved[2]=eventCap;h.reserved[3]=memoryCap;probeClose();
  std::memcpy(blob,&h,sizeof(h));
  auto& box=qdvd_game::qdvd_mailbox;
  box.bytes=h.size; box.address=U(blob);
  asm volatile("":::"memory");box.state=1;
}
}
