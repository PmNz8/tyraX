#pragma once
#include <tyra>
#include <cstdint>

namespace heightflight {
inline constexpr int LevelCount = 7;
struct Stats {
  uint32_t rebuilt, selected[LevelCount], drawn[LevelCount], triangles;
  uint32_t bufferBytes, assetBytes, updateTicks, drawTicks;
  // `rebuilt` remains as a compatibility alias for packWrites. Use the
  // separated counters below when attributing terrain work.
  uint32_t cacheMisses, nativePrepared, morphUpdates, packWrites;
  uint32_t surfaceRepacks, tileRecycles, bufferRecycles, poolFences;
  uint32_t poolFenceTicks, deferredSubmits;
};

// The default is the production PR #4 profile. Smaller values are manual
// presets of the same ownership model, not an alternate renderer backend.
struct Config {
  uint32_t logicalTileSlots = 384;
  uint32_t expandedBufferSlots = 128;
};

// Loads the Hesiod height source and its conservative block bounds once.
bool load(const Config& config = Config{});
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
