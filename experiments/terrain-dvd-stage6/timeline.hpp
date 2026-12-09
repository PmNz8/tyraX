#pragma once
#include <cstdint>
#include <cstring>

// The EE Count register wraps in 14.56 s. All deltas are unsigned, including
// the ones in the guest-only spin loop. No game, I/O poll or cache hook here.
namespace s6 {
using U=std::uint32_t;
using T=std::uint64_t;
constexpr U field=4920115, ms=294912, frames=1210, window=12;
constexpr U maxEvents=24576, maxStartup=256;
struct Clock {
  U last=0, gap=0, wraps=0;
  T total=0;
  T now(){
    U t; asm volatile("mfc0 %0,$9":"=r"(t)::"memory");
    if(!last && !total)last=t;
    U d=t-last;
    if(d>gap)gap=d;
    wraps+=t<last;
    last=t;
    return total+=d;
  }
};
inline Clock clock;
struct Row {
  T due, wait, set, beforeEnd, ended, flipIn, flipOut, readStart, readEnd, done;
  U iteration, pose, epoch, rawSet, camera[6], recording, context, address, pipelined;
  U sequence, presentContext, presentAddress, flips, previousReal, limiter, loop, stall;
  U choice, parent, donor, beneficiary, revision, activePage, pageSequence, job;
  planner_counts::Frame planner;
};
struct Startup {
  U events, dropped, slots, live, sequence, activePage, tag0, tag1, read, span, pageSequence;
  U bootTicks, initTicks, initRaw, clockOrigin, video, mode, buffers, vblank[12];
  U calibrationEnd, step, count, turn, flags, rowSize, traceBytes, extraBytes, reserved;
  U gsAddress,width,height,psm,pixels,readGeneration,readContext;
  U eventSize, headerSize, rowCount, maxGap, wraps, storage, keyCount, overflow;
};
struct BootEvent { U tick,kind,id,generation,birth,detail; };
struct BootSlot { U state,id,mask,generation,start,blocks,done,loaded,stamp,box,held,published; };
struct Draw { U iteration,id,mask,generation,slot,stamp,box,pos,color,records,package,material; };
struct Extra {
  Startup h;
  BootSlot slots[64];
  BootEvent boot[maxStartup];
  U eventTicks[maxEvents];
  Row rows[frames];
  Draw draws[64*window];
};
inline Extra data{};
inline Startup& h=data.h;
inline Row* current=nullptr;
inline T zero=0, shift=0;
inline U step=0;
inline bool hold=false, shot=false;
inline void startupEvent(U kind,U id,U gen,U birth,U detail){
  if(h.events==maxStartup){++h.dropped;return;}
  clock.now();
  data.boot[h.events++]={clock.last,kind,id,gen,birth,detail};
}
inline void until(T target){while(clock.now()<target){}}
inline void pose(U frame,U index,U epoch){
  Row& r=data.rows[frame];current=&r;
  r.iteration=frame;r.pose=index;r.epoch=epoch;
  r.wait=clock.now();
  if(!frame)zero=r.wait;
  r.due=zero+T(frame)*step;
  until(r.due+shift);
  r.set=clock.now();r.rawSet=clock.last;
  if(r.set>r.due+shift+ms/10)shift=r.set-r.due;
}
inline void append(unsigned char* base,U& bytes);
} // namespace s6
