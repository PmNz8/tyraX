#pragma once
#include <tyra>
#include <cstdint>

namespace heightflight {
inline constexpr int LevelCount = 7;
struct Stats {
  uint32_t rebuilt, selected[LevelCount], drawn[LevelCount], triangles;
  uint32_t bufferBytes, assetBytes, updateTicks, drawTicks;
};

// Loads the Hesiod height source and its conservative block bounds once.
bool load();
float height(float worldX, float worldZ);
struct LodButtons {
  bool rangeDown, rangeUp, removeLevel, restoreLevel;
};
void updateLodInput(const LodButtons& held, bool gameplayOwnsPad);
const char* lodLabel();
void draw(Tyra::StaticPipeline& pipeline, Tyra::StaPipInfoBag& worldInfo,
          const Tyra::Vec4& eye, const Tyra::Plane* frustum,
          bool useVu0 = true, bool neutralTint = false);
const Stats& stats();
}
