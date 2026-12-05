#pragma once
#include <algorithm>
#include <array>
#include <cstdint>

namespace terrain_scheduler {
enum Refusal : unsigned { Shape=1, Visible=2, Slots=4, Arena=8, Data=16, Fence=32 };
struct Lease {
  unsigned id=0, mask=0, begin=0, blocks=0, age=0;
  bool active=false, published=false, fallback=false, incoming=false, fence=false;
};
struct Extent {unsigned begin=0, blocks=0;};
struct Footprint {
  unsigned reason=0, missing=0, incomingBytes=0, largestFreeBytes=0;
  unsigned occupied=0, published=0, pinned=0, incoming=0, protectedSlots=0, reclaimable=0;
  unsigned uniquePeak=0, protectedBytes=0;
};
template<unsigned N>
struct Capacity {
  std::array<Lease,N> leases{};
  unsigned arenaBlocks=0,blockBytes=0;

  // Mirrors the store's address-ordered first fit. All matching variants are
  // protected before choosing victims, including a match late in the group.
  template<class Tx,class Blocks>
  Footprint acquire(const Tx& tx, Blocks blocks, int* assigned) {
    Footprint f{};
    std::array<bool,N> keep{};
    std::array<Extent,N+1> gaps{};
    unsigned gapCount=1;
    gaps[0]={0,arenaBlocks};
    auto occupy=[&](unsigned begin,unsigned length) {
      for(unsigned j=0;j<gapCount;++j) {
        const auto g=gaps[j];
        if(begin<g.begin || begin+length>g.begin+g.blocks)continue;
        const unsigned end=g.begin+g.blocks,after=begin+length;
        if(begin==g.begin && after==end) {
          for(unsigned t=j+1;t<gapCount;++t)gaps[t-1]=gaps[t];
          --gapCount;
        } else if(begin==g.begin)gaps[j]={after,end-after};
        else {
          gaps[j].blocks=begin-g.begin;
          if(after<end){for(unsigned t=gapCount;t>j+1;--t)gaps[t]=gaps[t-1];gaps[j+1]={after,end-after};++gapCount;}
        }
        return true;
      }
      return false;
    };
    for(unsigned i=0;i<N;++i){
      auto& l=leases[i]; if(!l.active)continue;
      if(!occupy(l.begin,l.blocks)){f.reason|=Arena;return f;}
      ++f.occupied;f.published+=l.published; f.pinned+=l.fallback;
      f.incoming+=l.incoming;f.protectedSlots+=l.fence;
      keep[i]=l.published||l.fallback||l.incoming||l.fence;
    }
    for(unsigned j=0;j<gapCount;++j)f.largestFreeBytes=std::max(f.largestFreeBytes,gaps[j].blocks*blockBytes);
    for(unsigned j=0;j<tx.count;++j){
      const auto v=tx.variants[j];assigned[j]=-1;
      for(unsigned i=0;i<N;++i)if(leases[i].active && leases[i].id==v.id && leases[i].mask==v.mask){
        keep[i]=true;assigned[j]=int(i);break;
      }
      if(assigned[j]<0){++f.missing;f.incomingBytes+=blocks(v.mask)*blockBytes;}
    }
    for(unsigned i=0;i<N;++i)if(leases[i].active){
      if(keep[i])f.protectedBytes+=leases[i].blocks*blockBytes;else ++f.reclaimable;
    }
    f.uniquePeak=f.occupied-f.reclaimable+f.missing;
    if(f.uniquePeak>N)f.reason|=Slots;
    if(f.protectedBytes+f.incomingBytes>arenaBlocks*blockBytes)f.reason|=Arena;
    if(f.reason)return f;
    auto freeExtent=[&](Extent e){
      unsigned j=0;while(j<gapCount && gaps[j].begin<e.begin)++j;
      const bool left=j && gaps[j-1].begin+gaps[j-1].blocks==e.begin;
      const bool right=j<gapCount && e.begin+e.blocks==gaps[j].begin;
      if(left){gaps[j-1].blocks+=e.blocks;if(!right)return;gaps[j-1].blocks+=gaps[j].blocks;
        for(unsigned t=j+1;t<gapCount;++t)gaps[t-1]=gaps[t];--gapCount;}
      else if(right){gaps[j].begin=e.begin;gaps[j].blocks+=e.blocks;}
      else{for(unsigned t=gapCount;t>j;--t)gaps[t]=gaps[t-1];gaps[j]=e;++gapCount;}
    };
    for(unsigned j=0;j<tx.count;++j){
      if(assigned[j]>=0)continue;
      auto v=tx.variants[j];const unsigned need=blocks(v.mask);
      int empty=-1;
      for(unsigned i=0;i<N;++i)if(!leases[i].active){empty=int(i);break;}
      for(;;){
        unsigned k=0;while(k<gapCount && gaps[k].blocks<need)++k;
        if(empty>=0 && k<gapCount){
          const unsigned start=gaps[k].begin;occupy(start,need);
          leases[empty]={v.id,v.mask,start,need,0,true,false,false,true,false};
          keep[empty]=true;assigned[j]=empty;break;
        }
        int oldest=-1;
        for(unsigned i=0;i<N;++i)if(leases[i].active && !keep[i] &&
          (oldest<0 || leases[i].age>leases[oldest].age))oldest=int(i);
        if(oldest<0){f.reason|=empty<0?Slots:Arena;return f;}
        freeExtent({leases[oldest].begin,leases[oldest].blocks});
        leases[oldest].active=false;empty=oldest;
      }
    }
    return f;
  }
  template<class Tx> void afterCompletion(const Tx& tx,const int* assigned) {
    // Look-ahead only. Real storage stays fenced through the renderer's
    // existing single-pending-frame completion protocol.
    for(auto& l:leases)if(l.active){
      l.fence=false;l.incoming=false;
      for(unsigned j=0;j<tx.cut.oldCount;++j)if(l.id==tx.cut.oldNodes[j])l.published=false;
      for(unsigned j=0;j<tx.count;++j)if(l.id==tx.variants[j].id)l.published=false;
    }
    for(unsigned j=0;j<tx.count;++j)leases[assigned[j]].published=true;
  }
};
}
