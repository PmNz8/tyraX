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
constexpr unsigned Tiles = 64, Unique = 289, Frames = 329;
enum class Arm { Hard, EE, VU };
const char* label(Arm arm);
FILE* openLocal(const char* name, const char* mode);
[[noreturn]] void fatal(const char* message);

struct Stream {
  std::vector<Vec4> positions;
  std::vector<Color> colors;
  StaPipColorBag color;
  StaPipBag bag;
  u32 version=1;
  void bind(size_t n, StaPipInfoBag& info, bool immutable) {
    positions.resize(n);
    colors.resize(n);
    bag.info=&info; bag.color=&color; bag.count=n; bag.vertices=positions.data();
    bag.contentVersion=&version; bag.bboxVersion=version; bag.immutableStreams=immutable;
    color.many=colors.data(); color.contentVersion=&version;
  }
  size_t bytes() const { return positions.capacity()*sizeof(Vec4)+colors.capacity()*sizeof(Color); }
};
struct Tier {
  Stream fixed;
  std::vector<u16> sourceCorners, parent, used;
  std::vector<float> targetShade;
};
struct Tile {
  Vec4 lo,hi;
  std::vector<Vec4> unique;
  Tier tiers[3];
};
struct Pose { Vec4 eye,look; int segment; };
struct Scene {
  std::array<Tile,Tiles> tiles;
  std::array<Stream,Tiles> scratch;
  std::array<Pose,Frames> route;
  size_t fixedBytes=0, sourceBytes=0, temporaryBytes=0;
  void load(Arm arm,StaPipInfoBag& info);
  Stream& deform(Tile& tile,int level,float t,unsigned slot,StaPipInfoBag& info);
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
