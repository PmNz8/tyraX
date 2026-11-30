#include "terrain_vu.hpp"
#include "terrain_bounds.hpp"
#include <tyra>
#include <algorithm>
#include <cstdint>
#include <vector>

extern u32 TerrainMorphCull_CodeStart, TerrainMorphCull_CodeEnd;
extern u32 TerrainMorphClip_CodeStart, TerrainMorphClip_CodeEnd;

namespace terrainvu {
namespace {
using namespace Tyra;

class TerrainProgram final : public StaPipVU1Program {
 public:
  TerrainProgram(StaPipProgramName slot, u32* start, u32* end)
      : StaPipVU1Program(slot, start, end,
            (static_cast<u64>(GIF_REG_XYZF2) << 4) | GIF_REG_RGBAQ, 2, 2) {}
  std::string getStringName() const override { return "Two-stream terrain"; }
 private:
  void addProgramQBufferDataToPacket(packet2_t* packet, StaPipQBuffer* source) const override {
    packet2_utils_vu_add_unpack_data(packet, VU1_STAPIP_VERT_DATA_ADDR,
                                    source->vertices, source->size, true);
    packet2_utils_vu_add_unpack_data(packet, VU1_STAPIP_VERT_DATA_ADDR + source->size,
                                    source->colors, source->size, true);
  }
};

struct BoundStream {
  const Vec4* base;
  const Color* delta;
  unsigned count;
};
std::vector<BoundStream> streams;
float previousWeight = -2.f;

const Color* boundDeltas(const Vec4* first, unsigned count) {
  const uintptr_t addr = reinterpret_cast<uintptr_t>(first);
  for (const auto& stream : streams) {
    const uintptr_t start = reinterpret_cast<uintptr_t>(stream.base);
    if (addr >= start && (addr - start) / sizeof(Vec4) + count <= stream.count)
      return stream.delta + (addr - start) / sizeof(Vec4);
  }
  return nullptr;
}
}

void install(Tyra::StaticPipeline& pipeline) {
  using namespace Tyra;
  static TerrainProgram cull(StaPipCullColor, &TerrainMorphCull_CodeStart,
                             &TerrainMorphCull_CodeEnd);
  static TerrainProgram clip(StaPipClipColor, &TerrainMorphClip_CodeStart,
                             &TerrainMorphClip_CodeEnd);
  const StaPipProgramName names[] = {StaPipCullColor, StaPipClipColor};
  StaPipVU1Program* programs[] = {&cull, &clip};
  pipeline.core.setResidentClasses(StaPipQBufferRenderer::StaPipClassColor);
  pipeline.core.setProgramOverrides(names, programs, 2);
  pipeline.core.setVuCustomEnabled(true);
  previousWeight = -2.f;
}

void weight(Tyra::StaticPipeline& pipeline, float t) {
  if (t == previousWeight) return;
  previousWeight = t;
  // The VU integer load reads the low half-word of the raw float. 1.0 has
  // an all-zero low word. Its successor has 1 in that lane on IEEE hardware.
  const float packedFlag = t >= 0.f ? 0x1.000002p0f : 0.f;
  pipeline.core.setVuParams(t, 128.f, packedFlag, 0.f);
}

void registerBounds(const Tyra::Vec4* base, const Tyra::Color* delta, unsigned count) {
  for (auto& stream : streams) if (stream.base == base) {
    stream = {base, delta, count};
    return;
  }
  streams.push_back({base, delta, count});
}

Tyra::CoreBBox partBounds(const Tyra::Vec4* mesh, unsigned first, unsigned count) {
  using namespace Tyra;
  const Vec4* base = mesh + first;
  CoreBBox result(base, count);
  const Color* delta = boundDeltas(base, count);
  if (!delta) return result;
  Vec4 lo = result.vertices[0], hi = result.vertices[7];
  for (unsigned j = 0; j < count; ++j) {
    const float target[] = {base[j].x + delta[j].r, base[j].y + delta[j].g,
                            base[j].z + delta[j].b};
    for (unsigned axis = 0; axis < 3; ++axis) {
      lo.xyzw[axis] = std::min(lo.xyzw[axis], target[axis]);
      hi.xyzw[axis] = std::max(hi.xyzw[axis], target[axis]);
    }
  }
  for (unsigned i = 0; i != 8; ++i) {
    result.vertices[i].set(i & 4 ? hi.x : lo.x, i & 2 ? hi.y : lo.y,
                           i & 1 ? hi.z : lo.z, 1.f);
  }
  return result;
}
}
