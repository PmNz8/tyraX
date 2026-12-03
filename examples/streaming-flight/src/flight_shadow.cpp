#include "flight_shadow.hpp"

#include "flight.hpp"
#include "height_flight.hpp"

#include <algorithm>
#include <array>
#include <cmath>

namespace flightshadow {
namespace {

// A slot owns every stream it submits. The renderer can retain a command for
// a few frames, so the lattice is rotated instead of overwriting the previous
// frame's vertices while VIF1 may still be reading them.
constexpr unsigned SlotCount = 4;
constexpr int Cells = 3;
constexpr int VerticesPerSlot = Cells * Cells * 6;

struct Slot {
  Tyra::M4x4 model;
  Tyra::StaPipInfoBag info;
  Tyra::StaPipColorBag colorBag;
  Tyra::StaPipBag bag;
  std::array<Tyra::Vec4, VerticesPerSlot> vertices{};
  std::array<Tyra::Color, VerticesPerSlot> colorData{};
  unsigned bboxVersion = 0, colorVersion = 0;

  Slot() {
    model.identity();
    configureInfo();
    colorBag.many = colorData.data();
    colorBag.contentVersion = &colorVersion;
    bag.info = &info;
    bag.color = &colorBag;
    bag.vertices = vertices.data();
    bag.count = VerticesPerSlot;
    bag.immutableStreams = false;
  }

  void configureInfo() {
    info.model = &model;
    info.shadingType = Tyra::TyraShadingFlat;
    info.frustumCulling = Tyra::PipelineInfoBagFrustumCulling_Precise;
    info.zTestType = Tyra::PipelineZTest_TestOnly;
    info.blendingEnabled = true;
    info.dynLightPick = false;
    info.dynamicLightReceive = false;
    info.spotLit = false;
    info.fullClipChecks = true;
  }
};

std::array<Slot, SlotCount> slots;
unsigned nextSlot = 0;

float clamp01(float value) {
  return std::clamp(value, 0.0F, 1.0F);
}

void writeCell(Slot& slot, int& at, const Tyra::Vec4& a,
               const Tyra::Vec4& b, const Tyra::Vec4& c,
               const Tyra::Vec4& d) {
  slot.vertices[at++] = a;
  slot.vertices[at++] = b;
  slot.vertices[at++] = c;
  slot.vertices[at++] = a;
  slot.vertices[at++] = c;
  slot.vertices[at++] = d;
}

}  // namespace

void draw(Tyra::StaticPipeline& pipe, const Tyra::StaPipInfoBag& world,
          const Tyra::M4x4& craftModel) {
  const auto& craft = flight::state();
  // The blob fades with altitude. At higher altitudes the aircraft's
  // direction-independent shadow would be visually misleading and the
  // receiver samples would be wasted.
  const float fade = clamp01(1.0F - std::max(0.0F, craft.agl - 5.0F) / 55.0F);
  if (!craft.exact || fade <= 0.01F) return;

  Slot& slot = slots[nextSlot++ % SlotCount];
  slot.info = world;
  slot.configureInfo();
  for (auto& color : slot.colorData) color = Tyra::Color(0.0F, 0.0F, 0.0F,
                                                          42.0F * fade);
  ++slot.colorVersion;

  // The lattice is slightly larger than the swept wing. Rotate it around the
  // aircraft heading so the footprint remains stable during a turn. A small
  // lift above the sampled terrain keeps the alpha pass from z-fighting with
  // the terrain, while TestOnly leaves the terrain depth untouched.
  constexpr float lift = 0.07F;
  // Rows follow the swept delta silhouette: the nose is narrow, the middle
  // row contains the wing tips, and the tail tapers again. These coordinates
  // match the glider vertices in glider.cpp. Reusing the actual model matrix
  // keeps this footprint in lockstep with the aircraft's pitch, bank and yaw.
  constexpr float rowZ[Cells + 1] = {2.10F, 0.20F, -1.25F, -1.55F};
  constexpr float rowHalfX[Cells + 1] = {0.05F, 1.30F, 2.20F, 0.05F};
  auto receiver = [&](float lx, float lz, Tyra::Vec4& result) {
    const Tyra::Vec4 transformed = craftModel * Tyra::Vec4(lx, 0.0F, lz, 1.0F);
    const float x = transformed.x;
    const float z = transformed.z;
    float ground = 0.0F;
    if (!heightflight::renderedHeight(x, z, ground)) return false;
    result.set(x, ground + lift, z, 1.0F);
    return true;
  };

  std::array<std::array<Tyra::Vec4, Cells + 1>, Cells + 1> grid{};
  for (int iz = 0; iz <= Cells; ++iz) {
    const float lz = rowZ[iz];
    for (int ix = 0; ix <= Cells; ++ix) {
      const float lx = -rowHalfX[iz] +
                       2.0F * rowHalfX[iz] * float(ix) / float(Cells);
      if (!receiver(lx, lz, grid[iz][ix])) return;
    }
  }

  int at = 0;
  for (int iz = 0; iz < Cells; ++iz) {
    for (int ix = 0; ix < Cells; ++ix) {
      writeCell(slot, at, grid[iz][ix], grid[iz][ix + 1],
                grid[iz + 1][ix + 1], grid[iz + 1][ix]);
    }
  }
  slot.bag.bboxVersion = ++slot.bboxVersion;
  pipe.core.render(&slot.bag);
}

}  // namespace flightshadow
