// Aggregate RAM census driver used for the shipped PR #4 CSVs.
// Copy to the generated game's src/ directory for a measurement build.
#include <kernel.h>
#include <malloc.h>
#include <unistd.h>
#include <algorithm>
#include <cstdio>
#include <cstdint>
#include "height_flight.hpp"

extern "C" volatile size_t __malloc_max_total_mem;
extern "C" volatile size_t __malloc_max_sbrked_mem;

namespace {
constexpr unsigned Phases = 6;
struct Phase {
  unsigned wholePeak = 0, wholeEnd = 0, frames = 0;
  unsigned allocatorPeak = 0, allocatorEnd = 0;
  unsigned arenaPeak = 0, arenaEnd = 0;
  unsigned allocatorHighWater = 0, arenaHighWater = 0;
  unsigned poolBytesPeak = 0, poolBytesEnd = 0;
  unsigned assetBytesPeak = 0, assetBytesEnd = 0;
  unsigned banksPeak = 0, banksCapacity = 0;
  unsigned cachePeak = 0, cacheBuckets = 0;
  unsigned signature = 2166136261u;
};
Phase results[Phases];
unsigned current = 0, routeFrame = 0, rate = 30;
bool active = false;

// Read-only newlib counters. No malloc/free hook is installed, so the census
// does not add a callback to every allocation in the ordinary game loop.
void sample() {
  if (!active) return;
  const auto top = reinterpret_cast<uintptr_t>(EndOfHeap());
  const auto brk = reinterpret_cast<uintptr_t>(sbrk(0));
  const auto info = mallinfo();
  const unsigned available = info.fordblks + (top > brk ? top - brk : 0);
  const unsigned whole = 32u * 1024 * 1024 - available;
  const auto pool = heightflight::poolStats();
  auto& result = results[current];
  result.wholeEnd = whole;
  result.wholePeak = std::max(result.wholePeak, whole);
  result.allocatorEnd = static_cast<unsigned>(info.uordblks);
  result.allocatorPeak = std::max(result.allocatorPeak, result.allocatorEnd);
  result.arenaEnd = static_cast<unsigned>(info.arena);
  result.arenaPeak = std::max(result.arenaPeak, result.arenaEnd);
  result.allocatorHighWater = std::max(result.allocatorHighWater,
                                       static_cast<unsigned>(__malloc_max_total_mem));
  result.arenaHighWater = std::max(result.arenaHighWater,
                                   static_cast<unsigned>(__malloc_max_sbrked_mem));
  result.poolBytesEnd = static_cast<unsigned>(pool.bankBytes);
  result.poolBytesPeak = std::max(result.poolBytesPeak,
                                  static_cast<unsigned>(pool.bankBytes));
  result.assetBytesEnd = static_cast<unsigned>(pool.assetBytes);
  result.assetBytesPeak = std::max(result.assetBytesPeak,
                                   static_cast<unsigned>(pool.assetBytes));
  result.banksCapacity = std::max(result.banksCapacity,
                                  static_cast<unsigned>(pool.bankCapacity));
  result.banksPeak = std::max(result.banksPeak,
                              static_cast<unsigned>(pool.bankCount));
  result.cacheBuckets = std::max(result.cacheBuckets,
                                 static_cast<unsigned>(pool.cacheBuckets));
  result.cachePeak = std::max(result.cachePeak,
                              static_cast<unsigned>(pool.cacheCount));
}
}

void ramBegin() {
  active = true;
  sample();
}

void ramMapReady() {
  if (auto* f = fopen(Tyra::FileUtils::fromCwd("60hz").c_str(), "rb")) {
    rate = 60;
    fclose(f);
  }
  sample();
  current = 1;
}

void ramCamera(Tyra::Vec4& eye, Tyra::Vec4& look) {
  if (!current) return;
  constexpr unsigned duration = 36;
  const unsigned targetHz = rate, prewarmFrames = 4 * rate;
  const unsigned lapFrames = duration * targetHz;
  const unsigned flightEnd = prewarmFrames + 2 * lapFrames;
  const unsigned capturedEnd = flightEnd + 4 * rate;
  const unsigned sim = routeFrame >= prewarmFrames ? routeFrame - prewarmFrames : 0;
  const unsigned step = sim % (duration * targetHz);
  if (routeFrame < prewarmFrames) {
    current = 1;
    eye = Tyra::Vec4(6.179746150970459f, 244.1321563720703f,
                     -327.065673828125f, 1.f);
    look = Tyra::Vec4(6.944273471832275f, 244.6314392089844f,
                      -327.4733581542969f, 1.f);
    sample();
    return;
  }
  if (routeFrame < flightEnd) current = 2 + sim / lapFrames;
  else if (routeFrame < capturedEnd) current = 4;
  else current = 5;
  sample();
  if (routeFrame >= flightEnd && routeFrame < capturedEnd) {
    eye = Tyra::Vec4(6.179746150970459f, 244.1321563720703f,
                     -327.065673828125f, 1.f);
    look = Tyra::Vec4(6.944273471832275f, 244.6314392089844f,
                      -327.4733581542969f, 1.f);
    return;
  }
  if (routeFrame >= capturedEnd) {
    constexpr float x = -300.f, z = -80.f, h = 16.f;
    constexpr float dx = .997551f, dz = .069943f;
    const float y = heightflight::height(x, z) + h;
    eye = Tyra::Vec4(x, y, z, 1.f);
    look = Tyra::Vec4(x + dx * 60.f, y, z + dz * 60.f, 1.f);
    return;
  }
  // The generated flight expressions are kept in the companion include.
  #include "normal_route.inc"
}

void ramEndFrame() {
  if (!current) return;
  auto& r = results[current];
  ++r.frames;
  const auto& terrain = heightflight::stats();
  r.signature = (r.signature ^ terrain.triangles) * 16777619u;
  for (auto count : terrain.drawn) r.signature = (r.signature ^ count) * 16777619u;
  sample();
  if (++routeFrame < (4 + 2 * 36 + 4 + 4) * rate) return;
  active = false;
  auto* f = fopen(Tyra::FileUtils::fromCwd("normal-ram.csv").c_str(), "wb");
  if (f) {
    fputs("phase,frames,whole_live_peak,whole_live_end,allocator_live_peak,allocator_live_end,allocator_high_water,arena_peak,arena_end,arena_high_water,pool_bytes_peak,pool_bytes_end,banks_peak,banks_capacity,cache_peak,cache_buckets,asset_bytes_peak,asset_bytes_end,draw_signature\n", f);
    for (unsigned i = 0; i < Phases; ++i)
      fprintf(f, "%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
              i, results[i].frames, results[i].wholePeak, results[i].wholeEnd,
              results[i].allocatorPeak, results[i].allocatorEnd,
              results[i].allocatorHighWater, results[i].arenaPeak,
              results[i].arenaEnd, results[i].arenaHighWater,
              results[i].poolBytesPeak, results[i].poolBytesEnd,
              results[i].banksPeak, results[i].banksCapacity,
              results[i].cachePeak, results[i].cacheBuckets,
              results[i].assetBytesPeak, results[i].assetBytesEnd,
              results[i].signature);
    fclose(f);
  }
  for (;;) SleepThread();
}
