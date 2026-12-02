#include "terrain_vu.hpp"
#include "terrain_bounds.hpp"
#include <tyra>
#include <algorithm>
#include <array>
#include <cstdint>
#include <vector>

extern u32 TerrainMorphCull_CodeStart, TerrainMorphCull_CodeEnd;
extern u32 TerrainMorphClip_CodeStart, TerrainMorphClip_CodeEnd;
extern u32 TerrainWireCull_CodeStart, TerrainWireCull_CodeEnd;
extern u32 TerrainWireClip_CodeStart, TerrainWireClip_CodeEnd;

namespace terrainvu {
namespace {
using namespace Tyra;

// Generated from the SDK's packet2_utils_vu_add_unpack_data output by the
// PR3 benchmark (b3a0f32d). The table contains only the two V4-32 attribute
// pairs used by the fill programs; REF addresses are patched per package.
struct alignas(16) VifTemplate {
  u32 word[8];
};

constexpr u32 kVertexDataAddress = VU1_STAPIP_VERT_DATA_ADDR;
static_assert(kVertexDataAddress == 2u, "Terrain VIF table expects the current VU1 vertex ABI");

constexpr VifTemplate makeVifTemplate(unsigned count) {
  const u32 ref = 0x30000000u | count;
  const u32 unpack = 0x6c00c000u | ((count & 255u) << 16);
  return {{ref, 0u, 0x01000101u, unpack | kVertexDataAddress,
           ref, 0u, 0x01000101u, unpack | (kVertexDataAddress + count)}};
}

constexpr std::array<VifTemplate, 257> makeVifTemplates() {
  std::array<VifTemplate, 257> result{};
  for (unsigned count = 0; count != result.size(); ++count)
    result[count] = makeVifTemplate(count);
  return result;
}

constexpr auto kVifTemplates = makeVifTemplates();
static_assert(sizeof(VifTemplate) == 32 && alignof(VifTemplate) == 16);

class TerrainProgram final : public StaPipVU1Program {
 public:
  TerrainProgram(StaPipProgramName slot, u32* start, u32* end,
                 bool withUV = false)
      : StaPipVU1Program(slot, start, end,
            withUV ? GIF_REG_ST | (static_cast<u64>(GIF_REG_RGBAQ) << 4) | (static_cast<u64>(GIF_REG_XYZF2) << 8)
                   : GIF_REG_RGBAQ | (static_cast<u64>(GIF_REG_XYZF2) << 4),
            withUV ? 3 : 2, withUV ? 3 : 2), textured(withUV) {}
  std::string getStringName() const override { return textured ? "Terrain wire" : "Terrain fill"; }
 private:
  bool textured;
  void addProgramQBufferDataToPacket(packet2_t* packet, StaPipQBuffer* source) const override {
    if (!textured) {
      TYRA_ASSERT(source->size < kVifTemplates.size(), "Terrain VIF template size");
      auto* tags = reinterpret_cast<VifTemplate*>(packet->next);
      *tags = kVifTemplates[source->size];
      tags->word[1] = reinterpret_cast<u32>(source->vertices) & 0x7fffffffu;
      tags->word[5] = reinterpret_cast<u32>(source->colors) & 0x7fffffffu;
      packet->next += 2;
      return;
    }
    packet2_utils_vu_add_unpack_data(packet, VU1_STAPIP_VERT_DATA_ADDR,
                                    source->vertices, source->size, true);
    u32 addr = VU1_STAPIP_VERT_DATA_ADDR + source->size;
    if (textured) {
      packet2_utils_vu_add_unpack_data(packet, addr, source->sts, source->size, true);
      addr += source->size;
    }
    packet2_utils_vu_add_unpack_data(packet, addr, source->colors, source->size, true);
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

void install(Tyra::StaticPipeline& pipeline, bool withWirePrograms) {
  using namespace Tyra;
  static TerrainProgram cull(StaPipCullColor, &TerrainMorphCull_CodeStart,
                             &TerrainMorphCull_CodeEnd);
  static TerrainProgram clip(StaPipClipColor, &TerrainMorphClip_CodeStart,
                             &TerrainMorphClip_CodeEnd);
  static TerrainProgram wireCull(StaPipCullTextureColor, &TerrainWireCull_CodeStart,
                                 &TerrainWireCull_CodeEnd, true);
  static TerrainProgram wireClip(StaPipClipTextureColor, &TerrainWireClip_CodeStart,
                                 &TerrainWireClip_CodeEnd, true);
  const StaPipProgramName names[] = {StaPipCullColor, StaPipClipColor, StaPipCullTextureColor, StaPipClipTextureColor};
  StaPipVU1Program* programs[] = {&cull, &clip, &wireCull, &wireClip};
  pipeline.core.setProgramOverrides(names, programs, withWirePrograms ? 4 : 2);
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
