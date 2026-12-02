#pragma once

#include "renderer/core/3d/bbox/core_bbox.hpp"

namespace terrainvu {
Tyra::CoreBBox partBounds(const Tyra::Vec4* mesh, unsigned first, unsigned count);
}
