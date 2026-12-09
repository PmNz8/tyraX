#include <algorithm>
#include <cmath>
#include <cstdio>
#include "terrain_heights.gen.hpp"

int main() {
  using namespace T2m;
  auto f=std::fopen("inputs/HEIGHT.BIN","rb");
  if (!f || std::fread(HM_0_HEIGHTS, sizeof(float),263169,f)!=263169) return 1;
  std::fclose(f);
  double worst=0;
  auto verify=[&](float x,float z,double y){
    double error=std::abs(terrainHeightAtScene(0,x*2-512,z*2-512)-y);
    if (!std::isfinite(error)) std::abort();
    worst=std::max(worst,error);
  };
  for(int z=0;z<=512;++z) for(int x=0;x<=512;++x){
    auto h=HM_0_HEIGHTS+513*z+x;
    verify(x,z,h[0]);
    if (x==512 || z==512) continue;
    double mid=(double(h[1])+h[513])*.5;
    verify(x+.25f,z+.25f,(h[0]+mid)*.5);
    verify(x+.5f,z+.5f,mid);
    verify(x+.75f,z+.75f,(h[514]+mid)*.5);
  }
  std::printf("263169 nodes, 786432 interior and diagonal checks, max %.12g m\n",worst);
  return worst>0.00005;
}
