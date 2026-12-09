#pragma once

#include <tyra>

namespace flightshadow {

// Draws the small, ground-conforming shadow below the streaming-flight
// aircraft. The patch samples only the already-installed height provider and
// never asks the DVD streamer for a page.
void draw(Tyra::StaticPipeline& pipe, const Tyra::StaPipInfoBag& world,
          const Tyra::M4x4& craftModel);

}  // namespace flightshadow
