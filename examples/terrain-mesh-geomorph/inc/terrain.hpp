#pragma once
#include <tyra>
#include "terrain_vu.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>

namespace fullmap {
using namespace Tyra;
Game& flight(Engine& engine);
constexpr unsigned Tiles = 64, Unique = 289;
FILE* openLocal(const char* name, const char* mode);
[[noreturn]] void fatal(const char* message);

struct Stream {
  std::vector<Vec4> positions;
  std::vector<Color> colors;
  StaPipColorBag color;
  StaPipBag bag;
  u32 version=1;
  void bind(size_t n, StaPipInfoBag& info) {
    positions.resize(n);
    colors.resize(n);
    bag.info=&info; bag.color=&color; bag.count=n; bag.vertices=positions.data();
    bag.contentVersion=&version; bag.bboxVersion=version; bag.immutableStreams=true;
    color.many=colors.data(); color.contentVersion=&version;
  }
};
struct Tile {
  Vec4 lo,hi;
  Stream tiers[3];
};
struct Pose { Vec4 eye,look; };
struct Scene {
  std::array<Tile,Tiles> tiles;
  void load(StaPipInfoBag& info);
};
inline float distance2(const Tile& tile,const Vec4& eye) {
  const float dx=eye.x-std::clamp(eye.x,tile.lo.x,tile.hi.x);
  const float dy=eye.y-std::clamp(eye.y,tile.lo.y,tile.hi.y);
  const float dz=eye.z-std::clamp(eye.z,tile.lo.z,tile.hi.z);
  return dx*dx+dy*dy+dz*dz;
}
inline int levelAt(float d2) { return d2>1024.f*1024.f?2:(d2>512.f*512.f?1:0); }
inline float weightAt(float d2,int lv) {
  float start=lv==0?448.f:960.f;
  if(lv==2 || d2<=start*start) return 0;
  return std::min(1.f,(sqrtf(d2)-start)/64.f);
}
}
