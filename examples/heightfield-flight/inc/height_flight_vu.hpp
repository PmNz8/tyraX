#pragma once

namespace Tyra { class Vec4; }

namespace heightflight {
// Each 9x9 grid is row-major. The outputs contain 81 entries.
void shadeVu(const float* heights, float spacing, float* intensity);
void positionsVu(const float* heights, float originX, float originZ,
                 float spacing, Tyra::Vec4* positions);
}
