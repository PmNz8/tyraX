#pragma once
#include <cstdint>
#include <algorithm>
namespace planner_counts {
using Word=std::uint32_t;
struct Frame {
  Word hits=0,misses=0,invalidations=0,evictions=0,steps=0,queries=0,fallback=0,maxOperation=0;
  Word service=0,initial=0,topology=0,view=0,resource=0,refresh=0,reused=0;
};
inline Frame frame{};
inline Word timer(){
#if defined(STAGE3_HOST)
  return 0;
#else
  Word t;asm volatile("mfc0 %0,$9":"=r"(t));return t;
#endif
}
inline void operation(Word t){frame.maxOperation=std::max(frame.maxOperation,timer()-t);}
struct Service { Word start=timer(); ~Service(){frame.service+=timer()-start;} };
}
