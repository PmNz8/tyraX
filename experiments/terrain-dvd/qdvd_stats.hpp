#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include "stage2.hpp"

namespace qdvd_game {
using Word = std::uint32_t;
struct Mailbox {
  Word magic, state, bytes, address, error, bootTicks, reads, readBytes;
  Word crcFailures, submits, publications, frame, lastNode, lba, generation;
  Word stage, nodes, inputBytes, streamCapacity, slotCount, bootReady, retries;
};
extern "C" { inline volatile Mailbox qdvd_mailbox = {0x314d4451u}; }
inline Word ticks() { return terrain_stage2::ticks(); }
inline void fail(Word code) {
  qdvd_mailbox.error=code;
  asm volatile("" ::: "memory");
  qdvd_mailbox.state=2;
}
struct Counters {
  Word select, prepare, submit, decode, maxAtom, ioTicks, readBytes, usedBytes;
  Word visited, desired, denied, bags, records, splits, merges, cancels, queue;
  Word ready, retiring, liveBytes, retiredBytes, fallback, maxErrorMilliPx;
  Word readDone, geometryDone, firstDraw, age, node, revision, requestFrame, generation;
  Word cutHash, drawHash, realReads, cacheHits, overTime, overGeom, blockedRam, flags;
};
struct Sample { terrain_stage2::Row clock; Counters q; terrain_stage2::Memory memory; };
struct Header {
  Word magic, format, rowBytes, rows, bootTicks, drainTicks, dropped, lostMemory;
  Word logBytes, tickHz, arenaBytes, packBytes, nodeCount, maxNodes, slots, indexBytes;
};
inline Counters current{};
inline Header* output=nullptr;
inline Word capacity=0;
inline Word epoch=0;
inline bool longRun=false;
inline int diagnostics=0;
inline int pacedSpeed=0;
// A fixed simulation clock for disc deadline tests. The production selector
// receives only the current camera and observed velocity.
template<class Height>
inline void fixedFlight(terrain_benchmark::Pose& pose,unsigned frame,Height height) {
  if (!pacedSpeed) return;
  const unsigned advance=frame<120 ? 0 : std::min(frame-120,1200u);
  const double path=double(advance)*pacedSpeed/60.0;
  const double leg=std::fmod(path,1280.0);
  const float x=-320.f+float(leg<=640 ? leg : 1280-leg);
  const float dir=leg<640 ? 1.f : -1.f;
  const float z=-96.f;
  const float agl=12.f+40.f*std::min(1.f,float(advance)/600.f);
  const float y=height(x,z)+agl;
  pose.eyeX=pose.focusX=x; pose.eyeY=y; pose.eyeZ=pose.focusZ=z;
  pose.atX=x+dir*8.82947593f; pose.atY=y-4.69471563f; pose.atZ=z;
}
// In diagnostic runs each frame stores five complete 1365-bit node masks.
// The main timing run does not allocate or fill them. Bits are little-endian.
constexpr Word maskWords=(1365+31)/32;
struct Masks { Word bits[5][maskWords]; };
struct Event { Word frame,kind,id,generation,birth,detail; };
struct TraceHead { Word magic,frames,events,dropped,maxEvents,maskSize,eventSize,reserved; };
inline Masks* masks=nullptr;
inline TraceHead* trace=nullptr;
inline Event* events=nullptr;
inline Word observation=0;
inline void mark(unsigned type,Word id) {
  if (masks && observation<capacity && id<1365) masks[observation].bits[type][id/32]|=1u<<(id%32);
}
inline void event(Word kind,Word id,Word gen,Word birth,Word detail=0) {
  if (!trace) return;
  if (trace->events==trace->maxEvents) { ++trace->dropped; return; }
  events[trace->events++]={observation,kind,id,gen,birth,detail};
}
inline Word bumped(Word hash, Word value) { return (hash ^ value) * 16777619u; }
inline void submitted() { ++epoch; qdvd_mailbox.frame=epoch; }
inline void startLog(Word count) {
  if (!count || output || qdvd_mailbox.state) return;
  if (count>40000) { fail(91); return; }
  capacity=count;
  const Word rowsBytes=sizeof(Header)+sizeof(Sample)*count;
  const Word traceBytes=(diagnostics && !longRun) ?
      sizeof(TraceHead)+count*sizeof(Masks)+8192*sizeof(Event) : 0;
  output=static_cast<Header*>(std::calloc(1,rowsBytes+traceBytes));
  if (!output) { fail(92); return; }
  output->magic=0x31524451u; output->format=1; output->rowBytes=sizeof(Sample);
  output->logBytes=rowsBytes+traceBytes;
  if (traceBytes) {
    trace=reinterpret_cast<TraceHead*>(reinterpret_cast<unsigned char*>(output)+rowsBytes);
    masks=reinterpret_cast<Masks*>(trace+1);
    events=reinterpret_cast<Event*>(masks+count);
    *trace={0x31544451u,count,0,0,8192,sizeof(Masks),sizeof(Event),0};
  }
  output->tickHz=294912000; output->maxNodes=1365;
}
inline void record(Word frame,Word limit,const terrain_stage2::Row& row,
                   const terrain_stage2::Memory* memory) {
  if (!output) startLog(limit);
  if (!output || qdvd_mailbox.state) return;
  if (frame>=capacity || frame!=output->rows) { fail(93); return; }
  auto& s=reinterpret_cast<Sample*>(output+1)[frame];
  s.clock=row; s.q=current;
  if (memory) s.memory=*memory;
  ++output->rows;
}
inline void finish(Word boot,Word drain,Word drops,Word lostMemory) {
  if (!output || qdvd_mailbox.state) return;
  output->bootTicks=boot; output->drainTicks=drain; output->dropped=drops;
  output->lostMemory=lostMemory; output->nodeCount=qdvd_mailbox.nodes;
  output->indexBytes=32+80*output->nodeCount;
  output->arenaBytes=qdvd_mailbox.streamCapacity; output->packBytes=qdvd_mailbox.inputBytes;
  output->slots=qdvd_mailbox.slotCount;
  qdvd_mailbox.address=reinterpret_cast<Word>(output);
  qdvd_mailbox.bytes=trace ? output->logBytes-(trace->maxEvents-trace->events)*sizeof(Event) :
      sizeof(Header)+output->rows*sizeof(Sample);
  asm volatile("" ::: "memory");
  qdvd_mailbox.state=1;
}
inline void enableLong() {
  using namespace terrain_stage2;
  if (!longRun || frame || !measuring) return;
  const unsigned n=terrain_benchmark::kEntryFrames+6*terrain_benchmark::kLegacyCycleFrames+600;
  if (limit==n) return;
  samples.reset(new(std::nothrow) Row[n]);
  if (!samples) { fail(94); return; }
  limit=n; terrain_stage2::capacity=n;
}
inline unsigned routeIndex(unsigned frame) {
  using namespace terrain_benchmark;
  if (!longRun || frame<kEntryFrames) return frame;
  const unsigned t=frame-kEntryFrames;
  return kEntryFrames+std::min(t,6*kLegacyCycleFrames-1)%kLegacyCycleFrames;
}
}  // namespace qdvd_game
