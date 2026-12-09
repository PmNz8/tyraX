#pragma once
#include "height_flight.hpp"
#include <zlib.h>

namespace h2 {
using namespace heightflight;
constexpr int block=32, count=WorldCells/block;
static_assert(block*SampleSpacing==64);
inline selection::Bounds bounds[count][count];
inline void prepare(float* map) {
  // Native samples cover all inner levels. Include the four corners of
  // every overlapping root cell too, bounding every convex parent blend.
  for(int z=0;z<count;++z) for(int x=0;x<count;++x){
    auto& b=bounds[z][x]; b={1e6f,-1e6f};
    auto add=[&](int i,int j){
      float y=map[j*WorldSamples+i];
      b.low=std::min(b.low,y); b.high=std::max(b.high,y);
    };
    for(int j=0;j<=block;++j)for(int i=0;i<=block;++i)add(x*block+i,z*block+j);
    for(int j=0;j<2;++j)for(int i=0;i<2;++i)add((x/2+i)*64,(z/2+j)*64);
  }
  StreamingSource src{};
  src.user=map;
  src.sample=[](void* data,int x,int z,int level,float* y,uint8_t* actual){
    *y=static_cast<float*>(data)[z*WorldSamples+x]; *actual=level;return true;
  };
  src.range=[](void*,int level,int x,int z,float* low,float* high){
    int n=selection::span(level);
    *low=1e6f; *high=-1e6f;
    for(int j=z*n/block;j<=((z+1)*n-1)/block;++j)
      for(int i=x*n/block;i<=((x+1)*n-1)/block;++i){
        *low=std::min(*low,bounds[j][i].low);
        *high=std::max(*high,bounds[j][i].high);
      }
    return true;
  };
  src.state=[](void*,int,int,int){return PageState::Ready;};
  src.request=[](void*,int,int,int,uint32_t){return true;};
  setStreamingSource(src);
}
inline bool read(float* map){
  constexpr size_t bytes=WorldSamples*WorldSamples*sizeof(float);
  FILE* f=std::fopen("cdrom0:\\HEIGHT.BIN;1","rb");
  if(!f)return false;
  bool valid=std::fread(map,1,bytes,f)==bytes && std::fgetc(f)==EOF;
  std::fclose(f);
  return valid && crc32(0,reinterpret_cast<Bytef*>(map),bytes)==3504943686u;
}
}
