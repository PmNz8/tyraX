#pragma once
#include <tyra>
#include <cstdint>
#include "height_selection.hpp"

namespace heightflight {
inline constexpr int LevelCount=selection::LevelCount, WorldCells=selection::WorldCells;
inline constexpr int WorldSamples=WorldCells+1;
inline constexpr float WorldOrigin=selection::Origin, SampleSpacing=selection::Spacing;
static_assert(WorldCells==(8<<(LevelCount-1)));
struct Stats {
  uint32_t firstDraws,maxReadyAge,returnHits,maxReturn,cancelled,rootTicks,fullTris,visitTicks,recycleTicks;
  uint32_t records, written, packets, lodTris[LevelCount], bankCount;
  uint32_t rebuilt, selected[LevelCount], drawn[LevelCount], triangles;
  uint32_t bufferBytes, assetBytes, updateTicks, drawTicks;
  // desired = ideal ready-tree selection, actual = submitted patches after
  // readiness/budget/frustum decisions, coverage = conservative LOD0-cell
  // area covered by those patches (not a copy of actual).
  uint32_t desired[LevelCount], actual[LevelCount], coverage[LevelCount];
  // `rebuilt` remains as a compatibility alias for packWrites. Use the
  // separated counters below when attributing terrain work.
  uint32_t cacheMisses, nativePrepared, morphUpdates, packWrites;
  // EE cycle counters for the corresponding per-frame work (PS2 COP0 ticks).
  uint32_t nativeTicks, morphTicks, packTicks;
  uint32_t surfaceRepacks, tileRecycles, bufferRecycles, poolFences;
  uint32_t poolFenceTicks, deferredSubmits;
  uint32_t prepareFallbacks, readinessFallbacks, agedFallbacks, activeNodes;
  uint32_t replayFrames, candidatePatches, prepareBudgetTicks;
  // Planning is measured separately from native preparation. logicalSlots is
  // the number of allocated Geometry records, while detailDeferred is a
  // per-frame 0/1 flag that a candidate could not yet be published.
  uint32_t planTicks, logicalBytes, logicalSlots, detailDeferred;
  selection::Audit planAudit{};
  uint32_t prepareTicks, prepareCalls, prepareFailures, prepareNoProgress;
  uint32_t prepareRootVisits, prepareTrimmed, prepareSlotRejects;
  uint32_t prepareFresh, prepareRefresh, pendingRetries, planPublications;
};

// The default is the production PR #4 profile. Smaller values are manual
// presets of the same ownership model, not an alternate renderer backend.
struct Config {
  int steps=4;
  bool morph=true;
  uint32_t logicalTileSlots = 384;
  uint32_t expandedBufferSlots = 320;
  uint32_t maxVisiblePatches = 192;
  float outerDistance = 288.0F;
  float horizonDistance = 4000.0F;
  // About 0.6 ms on the EE. Enough to finish a typical sibling group.
  uint32_t prepareBudgetTicks = 177000;
};

enum class PageState : uint8_t { Missing, Queued, Reading, Decoding, Ready, Error };

// The renderer does not own the DVD/cache implementation. The page provider
// supplies conservative readiness and height/range queries. There is no
// file-backed fallback in this sample: all detailed height data is owned by
// the provider and must be explicitly published as ready.
struct StreamingSource {
  void* user = nullptr;
  PageState (*state)(void*, int level, int x, int z) = nullptr;
  bool (*request)(void*, int level, int x, int z, uint32_t deadline) = nullptr;
  // `requestedLevel` identifies the LOD used for this query. The provider
  // returns the level that actually supplied the value, which may be a ready
  // parent while a finer page is still queued.
  // sampleX/sampleZ are clamped LOD0 lattice indices; convert with
  // WorldOrigin + SampleSpacing * index when the provider uses world metres.
  bool (*sample)(void*, int sampleX, int sampleZ, int requestedLevel,
                 float* height, uint8_t* sourceLevel) = nullptr;
  bool (*range)(void*, int level, int x, int z, float* low, float* high) = nullptr;
  // Increments when a page becomes ready or an eviction changes a query.
  uint32_t (*revision)(void*) = nullptr;
  // Optional per-patch revision. Unlike `revision`, this is used only to
  // refresh the tile whose owner/halo changed; a global publication must not
  // invalidate every prepared surface.
  uint32_t (*tileRevision)(void*, int level, int x, int z) = nullptr;
  void (*beginPatch)(void*, int level, int patchX, int patchZ) = nullptr;
};

struct HeightSample {
  float height = 0.0F;
  uint8_t sourceLevel = 0;
  bool ready = false;
};

// Connects the renderer to the bounded page provider and its conservative
// block bounds. The provider must be installed before calling load().
bool load(const Config& config = Config{});
void setStreamingSource(const StreamingSource& source);
const StreamingSource& streamingSource();
void setOuterDistance(float metres);
void setHorizonDistance(float metres);
// Diagnostic audit control: -1 is the normal selector; 6 keeps only horizon
// roots. It is intentionally separate from the gameplay LOD buttons.
void setDiagnosticMinimumLevel(int level);
int diagnosticMinimumLevel();
void setSelectionAuditEnabled(bool enabled);
bool selectionAuditEnabled();
unsigned outerDistance();
unsigned horizonDistance();
float height(float worldX, float worldZ);
HeightSample sample(float worldX, float worldZ, uint8_t requestedLevel = 0);
// Samples the triangle actually published by the current quadtree plan. This
// includes the selected LOD and its parent morph/stitch surface, so decals
// placed with this query do not expose a seam against the rendered terrain.
bool renderedHeight(float worldX, float worldZ, float& metres);
struct LodButtons {
  bool rangeDown, rangeUp, removeLevel, restoreLevel;
};
void updateLodInput(const LodButtons& held, bool gameplayOwnsPad);
const char* lodLabel();
void draw(Tyra::StaticPipeline& pipeline, Tyra::StaPipInfoBag& worldInfo,
          const Tyra::Vec4& eye, const Tyra::Plane* frustum);
const Stats& stats();
// Writes a stable 16-word snapshot for the flight benchmark recorder.
// [0] desired, [1] actual, [2] coverage, [3] replay frames,
// [4] prepare budget, [5] prepare fallbacks, [6] readiness fallbacks,
// [7] aged fallbacks, [8] active nodes, [9] candidate children,
// [10] cache misses, [11] native prepares, [12] morph updates,
// [13] pack writes, [14] tile recycles, [15] buffer recycles. Detailed plan
// timing, logical allocation and deferred-candidate counters are in Stats.
void writeTelemetry(volatile unsigned* row);
// Writes the effective selector configuration used by the current frame.
// The split values are integer millimetres to keep the PINE ABI endian-safe:
// [0] range multiplier in quarter-steps, [1] enabled level count,
// [2] logical tile cap, [3] expanded bank cap, [4] visible-child cap,
// [5] preparation budget in COP0 ticks, [6..13] split distances for LOD0..7,
// [14] diagnostic minimum LOD encoded as level+1 (-1 normal => 0).
constexpr unsigned kConfigTelemetryWords = 15;
void writeConfigTelemetry(volatile unsigned* row);
// Planner audit words: phase ticks and distance calls, per-level traversal
// and readiness counters, balance sizes, then preparation counters.
constexpr unsigned kPlanAuditTelemetryWords = 86;
void writePlanTelemetry(volatile unsigned* row);
}
