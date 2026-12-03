#include "flight_bench.hpp"
#include "flight_cull_audit.hpp"
#include "flight.hpp"
#include "height_flight.hpp"
#include "stream_pages.hpp"
#include <renderer/core/paths/path1/vif1_queue.hpp>
#include <kernel.h>
#include <libcdvd.h>
#include <ps2snd.h>
#include <malloc.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>

// The recorder reads this integer-only ABI through PCSX2 PINE. cmd[0] is
// published last. A row is published before its sequence becomes visible.
// Keep the first 139 row words stable for older recorders, then append the
// bounded page-audit snapshot. The command block likewise keeps its original
// eleven words at the same offsets; newer recorders discover the extension
// from the symbol size and only write it when the guest exports it.
constexpr unsigned Ring=128, LegacyColumns=139,
                   AuditColumns=streaming::kAuditTelemetryWords,
                   ConfigColumns=heightflight::kConfigTelemetryWords,
                   PlanColumns=heightflight::kPlanAuditTelemetryWords,
                   Columns=LegacyColumns+AuditColumns+ConfigColumns+PlanColumns,
                   ClockHz=294912000,
                   CommandWords=16;
extern "C" {
alignas(64) volatile unsigned flightCullRows[Ring][heightflight::cullaudit::Words]={};
alignas(64) volatile unsigned flightCmd[CommandWords]={};
alignas(64) volatile unsigned flightRows[Ring][Columns]={};
volatile unsigned flightPublished=0,flightReady=0,flightBootTicks=0;
extern volatile std::size_t __malloc_max_sbrked_mem;
extern char* __malloc_sbrk_base;
extern char _stack_size[];
int __real_CreateThread(ee_thread_t*);
int __real_DeleteThread(int);
}
namespace {
unsigned clockTicks() {
  unsigned v;
  asm volatile("mfc0 %0, $9":"=r"(v)::"memory");
  return v;
}
constexpr unsigned Marker=0x8b39ce74;
struct Stack {
  unsigned* low=nullptr;
  unsigned* cursor=nullptr;
  unsigned* high=nullptr;
  unsigned peak=0;
  int id=-1;
};
Stack stacks[24];
unsigned retiredPeak=0;
void paint(Stack& s,void* low,unsigned bytes,uintptr_t safeEnd) {
  auto* base=static_cast<unsigned*>(low);
  s.low=base;s.high=base+bytes/4;
  auto* end=reinterpret_cast<unsigned*>(std::min(safeEnd,reinterpret_cast<uintptr_t>(s.high))&~uintptr_t(3));
  if(end<s.low) end=s.low;
  std::fill(base,end,Marker);
  s.cursor=end;s.peak=(s.high-end)*sizeof(unsigned);
}
void survey(Stack& s) {
  // The unmarked upper region was live when measurement started. Count it
  // conservatively, then scan down from the previous high-water mark.
  if(!s.low) return;
  while(s.cursor>s.low && s.cursor[-1]!=Marker) --s.cursor;
  // MIPS stack frames can leave holes. Include isolated writes below cursor.
  for(auto p=s.low;p<s.cursor;++p) if(*p!=Marker) {s.cursor=p;break;}
  s.peak=std::max(s.peak,static_cast<unsigned>((s.high-s.cursor)*4));
}
unsigned reserveBytes=0, stackBytes=0, auxiliaryPeak=0, mainReserved=0;
volatile unsigned* reservation=nullptr;
unsigned reservationErrors=0;
// Ordinary play uses elapsed EE time. Only an explicit benchmark sets a pace.
unsigned stamp=0, previous=0, present=0, sequence=0, runFrame=0, rate=0, mode=0;
unsigned bootStamp=0, lastPeriod=0, previousWait=0, opticalService=0;
unsigned trialSetupTicks=0;
unsigned padAxes=0,padButtons=0,iopLargestFree=0,discType=0;
float simulationStep=1.f/60, routeTime=0, routeStart=0, routeScale=1;
unsigned diagnosticFlags=0;
unsigned ordered(float f) {unsigned v;std::memcpy(&v,&f,4);return v;}
}
extern "C" int __wrap_CreateThread(ee_thread_t* def) {
  Stack* target=nullptr;
  if(def && def->stack && def->stack_size>0)
    for(unsigned i=1;i<24;++i) if(!stacks[i].low) {target=&stacks[i];break;}
  if(target) paint(*target,def->stack,def->stack_size,UINTPTR_MAX);
  const int id=__real_CreateThread(def);
  if(target) {if(id>=0) target->id=id;else *target=Stack{};}
  return id;
}
extern "C" int __wrap_DeleteThread(int id) {
  for(auto& s:stacks) if(s.low&&s.id==id) {
    survey(s);retiredPeak=std::max(retiredPeak,s.peak);s=Stack{};
  }
  return __real_DeleteThread(id);
}
namespace flightbench {
void boot() {
  Tyra::Vif1Queue::setArenaReportEnabled(false);
  ee_thread_status_t st{};
  uintptr_t sp;asm volatile("move %0, $sp":"=r"(sp));
  if(ReferThreadStatus(GetThreadId(),&st)>=0 && st.stack_size>0) {
    const uintptr_t base=reinterpret_cast<uintptr_t>(st.stack);
    if(base>=0x100000 && base+1024<sp && sp<=base+st.stack_size) {
      paint(stacks[0],st.stack,st.stack_size,sp-1024);mainReserved=st.stack_size;
    }
  }
  // The main CRT thread uses the top of retail EE RAM when the ELF's
  // _stack is -1. Some kernels omit its stack pointer in ReferThreadStatus.
  if(!mainReserved) {
    const uintptr_t top=GetMemorySize();
    const uintptr_t size=reinterpret_cast<uintptr_t>(_stack_size);
    if(size>=16384 && size<top && sp>top-size+1024 && sp<=top) {
      paint(stacks[0],reinterpret_cast<void*>(top-size),size,sp-1024);
      mainReserved=size;
    }
  }
  bootStamp=clockTicks();
}
void begin() {
  stamp=clockTicks();
  // TyraX enters loop() during its loading screen, before bootFirstScene()
  // has installed the renderer and optical provider. Accept commands only
  // after that synchronous scene boot has returned.
  if(!bootStamp) return;
  if(!flightReady) {
    // The PS2SDK sound RPC exposes the largest free IOP sysmem block.
    // Sample once after loading the scene, outside the measured flight.
    iopLargestFree=sndQueryMaxFreeMemSize();
    discType=sceCdGetDiskType();
    stamp=clockTicks();flightBootTicks=stamp-bootStamp;flightReady=1;
  }
  lastPeriod=previous?stamp-previous:ClockHz/60;
  previous=stamp;
  if(flightCmd[0]!=sequence) {
    const unsigned setupStart=clockTicks();
    sequence=flightCmd[0];mode=flightCmd[1];
    rate=flightCmd[2]==60?60:(flightCmd[2]==30?30:0);
    if(flightCmd[3] && !reserveBytes) {
      constexpr unsigned size=8u*1024*1024;
      reservation=static_cast<volatile unsigned*>(std::malloc(size));
      if(reservation) {for(unsigned i=0;i<size/4;++i) reservation[i]=0x57fa23c1^i; reserveBytes=size;}
    }
    if(flightCmd[4]) heightflight::setOuterDistance(flightCmd[4]);
    if(flightCmd[5]) heightflight::setHorizonDistance(flightCmd[5]);
    streaming::configureDiscTest(flightCmd[6],flightCmd[7]);
    streaming::setPrefetchEnabled(flightCmd[8]==0);
    Tyra::Vif1Queue::setArenaReportEnabled(flightCmd[10]!=0);
    routeStart=float(static_cast<int>(flightCmd[11]))*.001f;
    routeScale=flightCmd[12]
        ? std::clamp(float(flightCmd[12])*.001f,0.f,8.f) : 1.f;
    diagnosticFlags=flightCmd[13];
    if (!flightCmd[15] && streaming::auditEnabled()) {
      for (auto& sample : flightRows)
        for (unsigned i=LegacyColumns;i<Columns;++i) sample[i]=0;
    }
    streaming::setAuditEnabled(flightCmd[15]!=0);
    heightflight::setSelectionAuditEnabled(flightCmd[15]!=0);
    heightflight::setDiagnosticMinimumLevel((diagnosticFlags & 1U) ? 7 : -1);
    flight::restart();runFrame=0;routeTime=routeStart;
    stamp=clockTicks();
    trialSetupTicks=stamp-setupStart;previous=stamp;previousWait=0;
  }
  if(flightCmd[9] && runFrame==flightCmd[9]) streaming::configureDiscTest(0,0);
  simulationStep=mode&&rate?1.f/rate:std::min(.2f,float(lastPeriod)/ClockHz);
  if (mode==3) routeTime=routeStart;
  else if (rate) routeTime=routeStart+float(runFrame)/rate*routeScale;
  else routeTime+=simulationStep*routeScale;
}
void advance(Tyra::Pad& pad,bool paused) {
  heightflight::cullaudit::begin(flightCmd[15]!=0,runFrame);
  const auto left=pad.getLeftJoyPad(),right=pad.getRightJoyPad();
  padAxes=unsigned(left.h)|(unsigned(left.v)<<8)|(unsigned(right.h)<<16)|(unsigned(right.v)<<24);
  const auto& buttons=pad.getPressed();
  padButtons=bool(buttons.R2)|(unsigned(bool(buttons.L2))<<1)|
             (unsigned(bool(buttons.Cross))<<2)|(unsigned(bool(buttons.Square))<<3);
  streaming::beginWorldFrame(simulationStep);
  if(mode==3) flight::update(pad,0,1,routeTime);
  else {
    float phase=routeTime;
    flight::update(pad,paused?0.f:simulationStep,paused?0:mode,phase);
  }
}
void beforePresent() {
  const unsigned start=clockTicks();
  streaming::serviceWorld();present=clockTicks();opticalService=present-start;
}
const char* flightHud() {
  static char out[48];const auto& s=flight::state();
  std::snprintf(out,sizeof(out),"AGL %.0F M  SPD %.0F M/S",double(s.agl),double(s.speed));return out;
}
const char* terrainHud() {
  static char out[48];const auto& r=heightflight::stats();
  std::snprintf(out,sizeof(out),"TRI %u  DVD %u",unsigned(r.triangles),unsigned(streaming::worldStats().reads));return out;
}
void finish(Tyra::Engine& engine, Tyra::StaticPipeline& pipe, const Tyra::Vec4& eye, const Tyra::Vec4& at) {
  const unsigned end=clockTicks();
  if((runFrame&127)==0) {
    for(auto& s:stacks) survey(s);
    stackBytes=stacks[0].peak;auxiliaryPeak=retiredPeak;
    for(unsigned i=1;i<24;++i) auxiliaryPeak+=stacks[i].peak;
    for(unsigned i=0;i<reserveBytes/4;i+=16384)
      if(reservation[i]!=(0x57fa23c1^i)) ++reservationErrors;
  }
  const auto& s=flight::state();const auto& r=heightflight::stats();
  const unsigned frame=flightPublished+1;
  auto* row=flightRows[frame%Ring];
  row[0]=0;
  row[1]=sequence;row[2]=runFrame;row[3]=mode;row[4]=rate;
  row[5]=lastPeriod;row[6]=end-stamp;row[7]=end-present;
  row[8]=ordered(routeTime);row[9]=ordered(flight::routeDuration());
  const float pose[]={s.x,s.y,s.z,s.yaw,s.pitch,s.agl,s.wanted,s.speed,s.speedLimit,s.brakeDistance,s.minimumClearance};
  for(unsigned i=0;i<11;++i) row[10+i]=ordered(pose[i]);
  row[21]=s.exact|s.dataLimited<<1|s.held<<2|s.contact<<3;
  row[22]=r.triangles;row[23]=r.nativePrepared;row[24]=r.morphUpdates;row[25]=r.packWrites;
  row[26]=r.tileRecycles;row[27]=r.poolFences;row[28]=r.poolFenceTicks;
  row[29]=r.updateTicks;row[30]=r.drawTicks;row[31]=r.bufferBytes;row[32]=streaming::residentWorldMetadataBytes();
  for(unsigned i=0;i<8;++i) {row[33+i]=r.selected[i];row[41+i]=r.drawn[i];}
  row[49]=reinterpret_cast<uintptr_t>(__malloc_sbrk_base);
  row[50]=__malloc_max_sbrked_mem;row[51]=mainReserved;row[52]=stackBytes;
  row[53]=auxiliaryPeak;row[54]=reserveBytes;
  row[55]=static_cast<unsigned>(engine.renderer.core.gs.vram.getFreeSpaceInMB()*1048576);
  // Providers append their counters to the same snapshot as the camera.
  streaming::writeTelemetry(row+56);
  heightflight::writeTelemetry(row+80);
  row[96]=previousWait;row[97]=lastPeriod-std::min(lastPeriod,previousWait);
  row[98]=pipe.core.getBakedPacketBytes();row[99]=pipe.core.getRetainedCommandBytes();
  row[100]=streaming::worldStats().queueTicks;
  const float view[]={eye.x,eye.y,eye.z,at.x,at.y,at.z};
  for(int i=0;i<6;++i) row[101+i]=ordered(view[i]);
  row[107]=streaming::worldCache()->residentBytes();
  row[108]=streaming::worldCache()->allocatedBytes();
  row[109]=reservationErrors;
  for(unsigned i=0;i<8;++i) row[110+i]=r.desired[i];
  row[118]=streaming::worldStats().queueFrames;
  row[119]=s.fineRequests;
  row[120]=r.nativeTicks;row[121]=r.morphTicks;row[122]=r.packTicks;row[123]=opticalService;
  row[124]=pipe.core.takeRetainedCommandHits();row[125]=pipe.core.takeRetainedCommandBuilds();
  row[126]=padAxes;row[127]=padButtons;
  row[128]=iopLargestFree;
  row[129]=discType;row[130]=streaming::directoryReadErrors();row[131]=streaming::directoryCrcErrors();
  row[132]=r.planTicks;row[133]=r.logicalBytes;row[134]=r.logicalSlots;row[135]=r.detailDeferred;
  row[136]=heightflight::outerDistance();row[137]=heightflight::horizonDistance();
  row[138]=trialSetupTicks;
  if (flightCmd[15]) {
    streaming::writeAuditTelemetry(row+LegacyColumns);
    heightflight::writePlanTelemetry(row+LegacyColumns+AuditColumns+ConfigColumns);
  }
  if (sequence)
    heightflight::writeConfigTelemetry(row+LegacyColumns+AuditColumns);
  if (heightflight::cullaudit::enabled) {
    auto* out=flightCullRows[frame%Ring];
    out[0]=0;
    for(unsigned i=1;i<heightflight::cullaudit::Words;++i)
      out[i]=heightflight::cullaudit::fields[i];
    out[0]=frame;
  }
  row[0]=frame;flightPublished=frame;++runFrame;
  const unsigned waitStart=clockTicks();
  if(rate) {const unsigned limit=ClockHz/rate;while(clockTicks()-stamp<limit) {}}
  previousWait=rate?clockTicks()-waitStart:0;
}
}
