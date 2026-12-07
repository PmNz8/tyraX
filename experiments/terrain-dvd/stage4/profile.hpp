#pragma once
#include <algorithm>
#include <cstdint>

namespace planner_probe {
using Word = std::uint32_t;
enum Region { Plan, Desired, Tally, Inspect, FundingSearch, SplitFits, MergeFits, Now,
              FullSplit, Assess, Recover, Finance, Physical, Acquire, Gaps, Copy, Dependency,
              SelectWork, FinalCheck, Propose, Prepare, Count };
struct Metric { Word calls, inclusive, own, longest; };
struct Row {
  Word frame, duplicates, dependencies, collisions;
  Metric metric[Count];
};
struct Trace { Word magic=0x34504651, rows=0, regions=Count, bytes=sizeof(Row); Row row[32]{}; };
inline Trace trace;
inline Row* active=nullptr;
inline Word top=0;
inline Word clock() { Word t; asm volatile("mfc0 %0,$9":"=r"(t)); return t; }
inline void begin(Word f) {
  bool sample=(f>=9591 && f<=9602) || (f>=3654 && f<=3662) || f==0 || f==120 || f==1320;
  active=sample && trace.rows<32 ? &trace.row[trace.rows++] : nullptr;
  if(active) active->frame=f;
}
struct Scope {
  Metric* metric=nullptr;
  Word start=0, previous=0;
  explicit Scope(Region index) {
    if(active){metric=&active->metric[index];previous=top;top=0;start=clock();}
  }
  ~Scope() {
    if(!metric)return;
    const Word elapsed=clock()-start;
    ++metric->calls;metric->inclusive+=elapsed;metric->own+=elapsed-top;
    metric->longest=std::max(metric->longest,elapsed);top=previous+elapsed;
  }
};
inline Word keys[256]{}, stamps[256]{};
inline void candidate(Word kind,Word node){
  if(!active)return;
  Word key=(node<<2)|kind, pos=(key*2654435761u)>>24;
  for(unsigned i=0;i<256;++i,pos=(pos+1)&255){
    if(stamps[pos]!=trace.rows){stamps[pos]=trace.rows;keys[pos]=key;return;}
    if(keys[pos]==key){++active->duplicates;return;}
  }
  ++active->collisions;
}
template<class T> inline T copy(const T& x){Scope meter(Copy);return x;}
}
