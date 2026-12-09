#pragma once

#include "height_morph.hpp"

namespace Tyra { class Vec4; class Color; }

namespace heightflight {
// Each 9x9 grid is row-major. The outputs contain 81 entries.
void shadeVu(const float* heights, float spacing, float* intensity);
void positionsVu(const float* heights, float originX, float originZ,
                 float spacing, Tyra::Vec4* positions);

// Gather the strip's source triples with VU0. Every strip is padded to a
// multiple of three by buildStrips(), so no scalar tail path is needed.
void packStripVu(const SurfaceGrid& grid, const std::uint16_t* byteOffsets,
                 int count, Tyra::Vec4* xyz, Tyra::Color* colors);
}
