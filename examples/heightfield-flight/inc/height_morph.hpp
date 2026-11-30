#pragma once
#include <array>
#include <cstdint>

namespace heightflight {
struct alignas(16) SurfaceVertex {
  float red, green, blue, height;
};
using SurfaceGrid = std::array<SurfaceVertex, 81>;
using CornerWeights = std::array<std::uint16_t, 4>;
inline constexpr int FullDetail = 1024;

// Evaluate the child against the four-by-four quadrant of the *displayed*
// parent. The two endpoints for an odd/odd point lie on the strip diagonal.
void morphGrid(const SurfaceGrid& parent, int quadrant, const SurfaceGrid& detail,
               const CornerWeights& weights, SurfaceGrid& out, bool useVu);
}
