#include "height_flight.hpp"
#include "flight_cull_audit.hpp"
#include "capture.hpp"
#include "height_selection.hpp"
#include "height_liveness.hpp"
#include "height_flight_vu.hpp"
#include "height_morph.hpp"
#include "height_morph_epochs.hpp"
#include "renderer/core/paths/path1/vif1_queue.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <memory>
#include <unordered_map>
#include <utility>
#include <vector>

namespace heightflight {
namespace {
using namespace Tyra;
constexpr int Side=WorldCells, Cells=8;
constexpr float Origin=WorldOrigin;
constexpr int RootLevel = LevelCount - 1;
constexpr int QuadrantCells = Cells / 2;
constexpr unsigned AllQuadrants = 0x0f;
// Indexed by the parent being subdivided. All distances are in world metres.
constexpr std::array<float, LevelCount> SplitDistance = {0, 12, 20, 36, 72, 144, 288};
constexpr int StepsPerUnit = 4;
constexpr int MaxRangeSteps = 2 * StepsPerUnit;
using Tint = std::array<float, 3>;
constexpr Tint LodTints[] = {
  {1.f, 0.f, 0.f},     // LOD 0: red
  {1.f, 0.5f, 0.f},    // LOD 1: orange
  {1.f, 1.f, 0.f},     // LOD 2: yellow
  {0.f, 1.f, 0.f},     // LOD 3: green
  {0.f, 1.f, 1.f},     // LOD 4: cyan
  {0.f, 0.f, 1.f},     // LOD 5: blue
  {1.f, 0.f, 1.f},     // LOD 6: magenta
};
static_assert(std::size(LodTints) == LevelCount);
StreamingSource streamSource{};
constexpr int stride(int level) { return 1 << level; }
int span(int level) { return Cells*stride(level); }
constexpr int grid(int level) { return (Side/Cells)>>level; }
std::uint32_t ticks() {
  u32 value; asm volatile("mfc0 %0, $9" : "=r"(value) : : "memory"); return value;
}
float world(int sample) { return Origin+SampleSpacing*sample; }
struct Range { float lo,hi; };
static_assert(sizeof(Range)==8);
struct Field {
  u32 bytes=0;

  float sample(int requestedLevel,int x,int z,uint8_t* sourceLevel=nullptr) const {
    // Patches include the final lattice edge (512). The page provider owns
    // the authored border alias, so retain that inclusive coordinate instead
    // of silently interpolating the last two interior samples forever.
    x=std::clamp(x,0,Side);
    z=std::clamp(z,0,Side);
    float value=120.f;
    uint8_t supplied=static_cast<uint8_t>(requestedLevel);
    if (streamSource.sample && streamSource.sample(streamSource.user,x,z,
          requestedLevel,&value,&supplied)) {
      if (sourceLevel) *sourceLevel=supplied;
      return value;
    }
    if (sourceLevel) *sourceLevel=static_cast<uint8_t>(LevelCount-1);
    return value;
  }

  Range range(int l,int ix,int iz) const {
    if (streamSource.range) {
      float lo=-10000,hi=10000;
      if (streamSource.range(streamSource.user,l,ix,iz,&lo,&hi)) return Range{lo,hi};
    }
    // A provider that cannot answer a conservative query must not make an
    // unbounded tile disappear. The fallback range keeps culling safe until
    // the provider publishes the region metadata.
    return Range{-10000,10000};
  }
};
bool loadField(Field& f) {
  // The streaming demo deliberately has one source of truth. Keeping the
  // old field.bin parser here would make a second, fully resident renderer
  // path easy to use accidentally and would hide missing DVD page wiring.
  f.bytes=0;
  return streamSource.sample && streamSource.range;
}

struct DrawBank;
struct Geometry {
  // Logical tile state deliberately does not own the expanded draw stream.
  // A bank can move between tiles only after all users of its old contents
  // have been submitted and fenced.
  static constexpr unsigned Capacity=192;
  SurfaceGrid native, blended;
  CornerWeights weights{};
  u32 version=0,surfaceVersion=0,parentVersion=0,packedSurface=0;
  u32 dataRevision=0;
  bool nativeReady=false;
  u32 lastSeen=0,pinnedBatch=0;
  std::array<u32,4> transitionCorners{};
  uint64_t key=0;
  int packedMask=-1;
  bool full=true, onStack=false;
  u8 protection=0;
  // The frame in which this tile was actually submitted. A prepared cache
  // entry can outlive the published plan, so shadow receivers must reject a
  // stale surface even when its native data is still resident.
  u32 lastDrawFrame=0, preparedAt=0;
  DrawBank* bank=nullptr;
  u32 bankGeneration=0;
  const SurfaceGrid& surface() const { return full ? native : blended; }
  Geometry* older=nullptr;
  Geometry* newer=nullptr;
  StaPipColorBag color;
  StaPipBag bag;
};
struct DrawBank {
  std::array<Vec4,Geometry::Capacity> xyz;
  std::array<Color,Geometry::Capacity> colors;
  Geometry* owner=nullptr;
  u32 generation=1;
  u32 pendingEpoch=0;
};
struct Runtime {
  static constexpr u8 ActiveProtection=1U;
  static constexpr u8 PendingProtection=2U;
  Config config;
  Field f;
  StaPipInfoBag terrainInfo;
  Stats last{};
  u32 frame=0,version=0,batchId=1;
  // Only nodes visited by the current camera live here. A world-sized mask
  // array would grow with the map even though most of the quadtree is idle.
  selection::Plan selectionPlan;
  // Keep the last complete topology drawable while a new candidate warms its
  // native surfaces. The candidate uses the same preparation path as drawing;
  // it is never exposed as a second renderer path.
  selection::Plan pendingPlan;
  selection::Plan readyPlan;
  bool pendingSelection=false;
  bool pendingComplete=false;
  bool pendingCapacityBlocked=false;
  Vec4 pendingEye;
  u32 pendingRevision=0;
  int pendingRootsPerAxis=0;
  // Strip boundaries must match the package size submitted to VU1.
  static constexpr int PackageVertices=99;
  struct Strip {
    std::array<u8,Geometry::Capacity> ids{};
    std::array<u16,Geometry::Capacity> byteOffsets{};
    int count=0;
  };
  std::array<Strip,AllQuadrants> strips{};
  std::array<u32,LevelCount> selected{};
  std::array<u32,LevelCount> idealSelected{};
  int rangeSteps=StepsPerUnit, enabledLevels=LevelCount;
  int diagnosticMinimumLevel=-1;
  bool selectionAuditEnabled=false;
  LodButtons previousButtons{};
  std::array<float,LevelCount> splitSquared{}, inverseBand{};
  float horizonSquared=0.f;
  char lodText[32]{};
  bool lodChanged=true;
  void updateLodSettings() {
    constexpr float innerFraction=.65f;
    const float scale=static_cast<float>(rangeSteps)/StepsPerUnit;
    for (int l=1;l<LevelCount;++l) {
      const float nominal=l==LevelCount-1 ? config.outerDistance : SplitDistance[l];
      const float outer=nominal*scale;
      splitSquared[l]=outer*outer;
      inverseBand[l]=outer>0.f ? 1.f/(splitSquared[l]*(1.f-innerFraction*innerFraction)) : 0.f;
    }
    horizonSquared=config.horizonDistance*config.horizonDistance;
    std::snprintf(lodText,sizeof(lodText),"OUTER %.0f  HORIZON %.0f  LODS %d/%d",
                  config.outerDistance,config.horizonDistance,enabledLevels,LevelCount);
    lodChanged=true;
    pendingRootsPerAxis=-1;
  }
  Vec4 previousEye;
  bool selectionChanged=true;
  static constexpr unsigned ReplayDelay = 8;
  static constexpr unsigned TemporalMorphFrames = 8;
  unsigned unchangedDraws=0;
  std::unordered_map<uint64_t,std::unique_ptr<Geometry>> cache;
  MorphEpochTable morphEpochs;
  Geometry* oldest=nullptr;
  Geometry* newest=nullptr;
  std::vector<Geometry*> draws;
  std::vector<std::unique_ptr<DrawBank>> banks;
  unsigned nextBank=0,pendingBanks=0;
  u32 fenceEpoch=1;
  uint32_t maxVisiblePatches=192;
  uint32_t admittedChildren=0;
  uint32_t rootCursor=0;
  uint32_t sourceRevision=0;
  uint32_t prepareStart=0;
  uint32_t nativeFrameTicks=0;
  uint32_t overflowPrepares=0;
  // Set only when a pending-plan admission fails because every logical slot
  // is protected or otherwise unavailable. Page readiness and prepare-budget
  // misses must not trigger active-plan coarsening.
  bool slotPressure=false;
  explicit Runtime(const Config& value):config(value) {
    config.logicalTileSlots=std::max<uint32_t>(static_cast<uint32_t>(LevelCount),config.logicalTileSlots);
    config.expandedBufferSlots=std::max<uint32_t>(1,config.expandedBufferSlots);
    // Admission is grouped by candidate siblings. A capacity below four
    // would otherwise make every split impossible and starve refinement.
    maxVisiblePatches=std::max<uint32_t>(4,config.maxVisiblePatches);
    selectionPlan.masks.reserve(1024);
    pendingPlan.masks.reserve(1024);
    readyPlan.masks.reserve(1024);
    selectionPlan.coarseCorners.reserve(1024);
    pendingPlan.coarseCorners.reserve(1024);
    readyPlan.coarseCorners.reserve(1024);
  }
  bool ensurePage(int l,int ix,int iz,uint32_t deadline) {
    if (!streamSource.state) return true;
    const PageState state=streamSource.state(streamSource.user,l,ix,iz);
    if (state==PageState::Ready) return true;
    if (streamSource.request) streamSource.request(streamSource.user,l,ix,iz,deadline);
    return false;
  }
  bool prepareAllowed(int l) {
    if (l==RootLevel || !config.prepareBudgetTicks ||
        nativeFrameTicks<config.prepareBudgetTicks) return true;
    // The roots are intentionally cheap and may all be initialized during
    // the first frame. Permit a small bounded child grant after the measured
    // budget so the first refinement quartet cannot be starved forever. The
    // grant is reset each frame and quartet admission caps its topology cost.
    // The elapsed-time ceiling prevents four unusually expensive pages from
    // turning the count-based grant into an unbounded frame spike.
    const u32 extra=std::max<u32>(config.prepareBudgetTicks/2,4096);
    if (overflowPrepares>=4) return false;
    // Always give one child unit a chance, even if root preparation or an
    // unusually long preceding frame crossed the measured cutoff.
    if (overflowPrepares && nativeFrameTicks>=
        config.prepareBudgetTicks+extra) return false;
    ++overflowPrepares;
    return true;
  }
  bool owns(const Geometry& tile,const DrawBank& bank) const {
    return tile.bank==&bank && bank.owner==&tile &&
        tile.bankGeneration==bank.generation;
  }
  u32 morphVertexStart(int sampleX,int sampleZ) {
    const uint64_t key=(uint64_t(static_cast<unsigned>(sampleZ))<<24) |
        uint64_t(static_cast<unsigned>(sampleX));
    return morphEpochs.touch(key,frame);
  }
  void keepMorphCorners(int level,int ix,int iz) {
    const int baseX=ix*span(level),baseZ=iz*span(level),step=span(level);
    for (unsigned k=0;k<4;++k)
      morphVertexStart(baseX+(k&1)*step,baseZ+(k>>1)*step);
  }
  void detach(DrawBank& bank) {
    auto* old=bank.owner;
    if (old && old->bank==&bank) {
      old->bank=nullptr;
      old->bankGeneration=0;
      old->packedMask=-1;
      old->packedSurface=0;
      old->bag.vertices=nullptr;
      old->bag.count=0;
      old->color.many=nullptr;
    }
    bank.owner=nullptr;
    ++bank.generation;
    if (!bank.generation) ++bank.generation;
  }
  unsigned bankBytes() const {
    return static_cast<unsigned>(banks.capacity()*sizeof(std::unique_ptr<DrawBank>) +
        banks.size()*sizeof(DrawBank));
  }
  void submit(StaticPipeline& pipe) {
    if (draws.empty()) return;
    const u32 start=ticks();
    // The frozen scene already owns the terrain submission batch.
    for (auto* tile:draws) {
      TYRA_ASSERT(tile->bank && owns(*tile,*tile->bank),
                  "Heightfield draw bank ownership");
      if (tile->bank->pendingEpoch!=fenceEpoch) {
        tile->bank->pendingEpoch=fenceEpoch;
        ++pendingBanks;
      }
      pipe.core.render(&tile->bag);
    }

    last.drawTicks+=ticks()-start;
    ++last.deferredSubmits;
    draws.clear();
    ++batchId;
  }
  void fence(StaticPipeline& pipe) {
    if (!pendingBanks) return;
    const u32 start=ticks();
    pipe.core.flushDeferred();
    Vif1Queue::drain();
    last.poolFenceTicks+=ticks()-start;
    pendingBanks=0;
    ++fenceEpoch;
    if (!fenceEpoch) {
      fenceEpoch=1;
      for (auto& bank:banks) bank->pendingEpoch=0;
    }
    ++last.poolFences;
  }
  DrawBank& acquireBank(Geometry& tile,StaticPipeline& pipe) {
    if (tile.bank && owns(tile,*tile.bank)) return *tile.bank;
    tile.bank=nullptr;
    tile.bankGeneration=0;
    if (banks.size()<config.expandedBufferSlots) {
      auto bank=std::make_unique<DrawBank>();
      auto* result=bank.get();
      result->owner=&tile;
      tile.bank=result;
      tile.bankGeneration=result->generation;
      banks.push_back(std::move(bank));
      tile.packedMask=-1;
      tile.packedSurface=0;
      return *result;
    }

    const unsigned count=static_cast<unsigned>(banks.size());
    auto& candidate=*banks[nextBank];
    nextBank=(nextBank+1)%count;
    const u32 recycleStart=ticks();
    auto* old=candidate.owner;
    if (old && old->pinnedBatch==batchId) submit(pipe);
    if (candidate.pendingEpoch==fenceEpoch) fence(pipe);
    detach(candidate);
    auto* result=&candidate;
    result->owner=&tile;
    tile.bank=result;
    tile.bankGeneration=result->generation;
    tile.packedMask=-1;
    tile.packedSurface=0;
    last.recycleTicks+=ticks()-recycleStart;
    ++last.bufferRecycles;
    return *result;
  }
  Geometry* acquire(uint64_t key,StaticPipeline& pipe) {
    auto it=cache.find(key);
    Geometry* slot=nullptr;
    if (it!=cache.end()) {
      slot=it->second.get();
    } else {
      ++last.cacheMisses;
      auto* recyclable=oldest;
      while (recyclable &&
             (recyclable->onStack || recyclable->protection))
        recyclable=recyclable->newer;
      if (recyclable && (frame-recyclable->lastSeen>12 ||
                         cache.size()>=config.logicalTileSlots)) {
        const u32 recycleStart=ticks();
        if (recyclable->pinnedBatch==batchId) submit(pipe);
        if (recyclable->bank && recyclable->bank->pendingEpoch==fenceEpoch) fence(pipe);
        slot=recyclable;
        auto node=cache.extract(slot->key);
        node.key()=key;
        cache.insert(std::move(node));
        slot->key=key;
        slot->version=slot->surfaceVersion=slot->packedSurface=0;
        slot->dataRevision=0;
        slot->nativeReady=false;
        slot->protection=0;
        slot->lastDrawFrame=0;
        slot->lastSeen=0;
        slot->transitionCorners={};
        slot->parentVersion=0;
        slot->full=true;
        slot->weights={};
        slot->packedMask=-1;
        last.recycleTicks+=ticks()-recycleStart;
        ++last.tileRecycles;
      } else {
        if (cache.size()>=config.logicalTileSlots) {
          slotPressure=true;
          return nullptr;
        }
        auto owner=std::make_unique<Geometry>();
        slot=owner.get();
        slot->key=key;
        cache.emplace(key,std::move(owner));
      }
    }
    if (slot!=newest) {
      if (slot->older) slot->older->newer=slot->newer;
      if (slot->newer) slot->newer->older=slot->older;
      if (slot==oldest) oldest=slot->newer;
      slot->older=newest;slot->newer=nullptr;
      if (newest) newest->newer=slot;
      newest=slot;
      if (!oldest) oldest=slot;
    }
    return slot;
  }
  static uint64_t nodeKey(int l,int ix,int iz) {
    // 24 bits per coordinate leave room for larger authored worlds and avoid
    // the old 9-bit x/z packing, which collided on the 8192 m map.
    return (uint64_t(static_cast<unsigned>(l))<<48) |
        (uint64_t(static_cast<unsigned>(iz))<<24) |
        uint64_t(static_cast<unsigned>(ix));
  }
  struct SelectionProvider {
    Runtime& runtime;
    selection::Bounds bounds(int l,int ix,int iz) const {
      const auto range=runtime.f.range(l,ix,iz);
      return selection::Bounds{
        range.lo-.1f,
        range.hi+.1f};
    }
    bool ready(int l,int ix,int iz) {
      const auto cached=runtime.cache.find(Runtime::nodeKey(l,ix,iz));
      if (cached!=runtime.cache.end() &&
          (cached->second->surfaceVersion || cached->second->nativeReady))
        return true;
      // Priority 0 is the flight-critical request class. Render keeps a
      // second readiness guard with priority 1 for a late page transition.
      return runtime.ensurePage(l,ix,iz,0);
    }
  };
  float dist2(int l,int ix,int iz,const Vec4& eye) const {
    const int width=span(l);
    const float x=world(ix*width),z=world(iz*width),sz=SampleSpacing*width;
    const auto r=f.range(l,ix,iz);
    const float bottom=r.lo-.1f, top=r.hi+.1f;
    const float dx=std::max(0.f,std::max(x-eye.x,eye.x-x-sz));
    const float dy=std::max(0.f,std::max(bottom-eye.y,eye.y-top));
    const float dz=std::max(0.f,std::max(z-eye.z,eye.z-z-sz));
    return dx*dx+dy*dy+dz*dz;
  }
  void rebuildSelection(selection::Plan& target,const Vec4& eye,
                        int rootsPerAxis) {
    selection::Options options;
    options.splitSquared=splitSquared;
    options.horizonSquared=horizonSquared;
    options.enabledLevels=enabledLevels;
    // Admission is an ideal candidate budget, not a promise to allocate one
    // Geometry record for every candidate leaf. The preparation phase below
    // enforces the real logical-slot limit and prunes unprepared branches.
    // Keep enough near-camera reserve for the 2:1 halo; otherwise the child
    // admission counter can spend the whole budget on coarse siblings before
    // a low-AGL chain reaches LOD0.
    options.maxChildren=maxVisiblePatches;
    options.nearReserve=std::max<uint32_t>(320,
        config.logicalTileSlots/2);
    options.nearDistanceSquared=splitSquared[RootLevel];
    options.rootCursor=rootCursor;
    options.forcedMinimumLevel=diagnosticMinimumLevel;
    options.audit=selectionAuditEnabled ? &target.audit : nullptr;
    options.tick=selectionAuditEnabled ? &ticks : nullptr;
    SelectionProvider provider{*this};
    const selection::Eye hostEye{eye.x,eye.y,eye.z};
    selection::buildInto(target,options,hostEye,rootsPerAxis,provider);
    if (selectionAuditEnabled) last.planAudit=target.audit;
  }
  void publishSelection(selection::Plan&& target) {
    std::swap(selectionPlan,target);
    std::copy(selectionPlan.selected.begin(),selectionPlan.selected.end(),selected.begin());
    std::copy(selectionPlan.desired.begin(),selectionPlan.desired.end(),idealSelected.begin());
    admittedChildren=selectionPlan.admittedChildren;
  }
  void clearProtection(u8 bit);
  void markPlanProtection(const selection::Plan& plan,int rootsPerAxis,u8 bit);
  void releaseInactiveRoots(const Vec4& eye,int rootsPerAxis);
  bool logicalSlotAvailable(uint64_t key) const;
  bool coarsenActiveForCapacity(int rootsPerAxis);
  bool trimPreparedNode(selection::Plan& plan,int l,int ix,int iz);
  template <typename Function>
  void forEachRoot(int rootsPerAxis,Function&& function) const {
    const int count=rootsPerAxis*rootsPerAxis;
    if (count<=0) return;
    if (selectionPlan.rootOrder.size()==static_cast<std::size_t>(count)) {
      for (const int linear:selectionPlan.rootOrder) {
        const int x=linear%rootsPerAxis,z=linear/rootsPerAxis;
        if (selectionPlan.masks.count(nodeKey(RootLevel,x,z)))
          function(x,z);
      }
      return;
    }
    const unsigned cursor=rootCursor%static_cast<unsigned>(count);
    for (int n=0;n<count;++n) {
      const int linear=(static_cast<int>(cursor)+n)%count;
      const int x=linear%rootsPerAxis,z=linear/rootsPerAxis;
      if (selectionPlan.masks.count(nodeKey(RootLevel,x,z)))
        function(x,z);
    }
  }
  void prepare(Geometry& tile,int l,int ix,int iz);
  bool prepareTile(int l,int ix,int iz,StaticPipeline& pipe);
  bool preparePlanNode(const selection::Plan& plan,int l,int ix,int iz,
                       StaticPipeline& pipe);
  bool preparePendingPlan(StaticPipeline& pipe,int rootsPerAxis);
  CornerWeights detailWeights(int level,int ix,int iz,const Vec4& eye,const SurfaceGrid& raw) const;
  void pack(Geometry& tile,int l,int ix,int iz,u8 mask,bool fresh,
            StaticPipeline& pipe,StaPipInfoBag& info);
  bool renderTree(int l,int ix,int iz,Geometry* parent,const Vec4& eye,const Range rootBounds,
                  const Plane* planes,StaticPipeline& pipe,StaPipInfoBag& info);
  bool renderedSurfaceHeight(const Geometry& tile,int l,int ix,int iz,
                             float worldX,float worldZ,float& metres) const;
  bool renderedHeight(float worldX,float worldZ,float& metres) const;
  void buildStrips();
};
Runtime* scene=nullptr;
Stats emptyStats{};
void Runtime::prepare(Geometry& tile,int l,int ix,int iz) {
  if(streamSource.beginPatch) streamSource.beginPatch(streamSource.user,l,ix,iz);
  alignas(16) float heights[81], shade[81];
  const int step=stride(l),sx=ix*span(l),sz=iz*span(l);
  const float spacing=SampleSpacing*step;
  const auto read=[&](int x,int z) {
    uint8_t sourceLevel=static_cast<uint8_t>(l);
    const float value=f.sample(l,x,z,&sourceLevel);
    if (sourceLevel>l) ++last.agedFallbacks;
    return value;
  };
  for (int z=0;z<9;++z) for (int x=0;x<9;++x)
    heights[9*z+x]=read(sx+x*step,sz+z*step);

  shadeVu(heights,spacing,shade);

  // The two patches sharing a border must have the same native lighting there.
  const auto& tint=LodTints[l];
  for (int z=0;z<9;++z) for (int x=0;x<9;++x) {
    const int i=9*z+x,px=sx+x*step,pz=sz+z*step;
    if (x==0 || x==8 || z==0 || z==8) {
      const float west=x?heights[i-1]:read(px-step,pz);
      const float east=x<8?heights[i+1]:read(px+step,pz);
      const float north=z?heights[i-9]:read(px,pz-step);
      const float south=z<8?heights[i+9]:read(px,pz+step);
      const float nx=.5f*(west-east),nz=.5f*(north-south);
      const float light=(.37f*nx+.82f*spacing+.44f*nz)/sqrtf(nx*nx+spacing*spacing+nz*nz);
      shade[i]=220.f*(.55f+.45f*std::clamp(light,0.f,1.f));
    }
    tile.native[i]={shade[i]*tint[0],shade[i]*tint[1],shade[i]*tint[2],heights[i]};
  }
  tile.dataRevision=streamSource.tileRevision ?
      streamSource.tileRevision(streamSource.user,l,ix,iz) : 0;
  tile.nativeReady=true;
  pendingCapacityBlocked=false;
}

bool Runtime::prepareTile(int l,int ix,int iz,StaticPipeline& pipe) {
  auto* tileSlot=acquire(nodeKey(l,ix,iz),pipe);
  if (!tileSlot) return false;
  auto& tile=*tileSlot;
  const bool fresh=!tile.nativeReady;
  bool refresh=streamSource.tileRevision && tile.nativeReady &&
      tile.dataRevision!=streamSource.tileRevision(streamSource.user,l,ix,iz);
  if (fresh && l < enabledLevels && !ensurePage(l,ix,iz,1)) {
    ++last.readinessFallbacks;
    return false;
  }
  if (refresh && l < enabledLevels && streamSource.state &&
      streamSource.state(streamSource.user,l,ix,iz)!=PageState::Ready) {
    // The old native surface remains valid while the owner page is queued.
    refresh=false;
  }
  if (fresh || refresh) {
    if (fresh) ++last.prepareFresh;
    else ++last.prepareRefresh;
    if (!prepareAllowed(l)) {
      ++last.prepareFallbacks;
      // An already prepared surface remains usable by the published plan.
      return !fresh && tile.nativeReady;
    }
    const u32 nativeStart=ticks();
    prepare(tile,l,ix,iz);
    const u32 elapsed=ticks()-nativeStart;
    nativeFrameTicks+=elapsed;
    last.nativeTicks+=elapsed;
    tile.preparedAt=frame;
    if(l==RootLevel)last.rootTicks+=elapsed;
    ++last.nativePrepared;
  }
  return tile.nativeReady;
}

void Runtime::clearProtection(const u8 bit) {
  pendingCapacityBlocked=false;
  for (auto& entry:cache) entry.second->protection&=static_cast<u8>(~bit);
}

void Runtime::markPlanProtection(const selection::Plan& plan,
                                 const int rootsPerAxis,const u8 bit) {
  auto mark=[&](auto&& self,const int l,const int ix,const int iz)->void {
    if (l<0) return;
    if (l<enabledLevels) {
      const auto found=cache.find(nodeKey(l,ix,iz));
      if (found!=cache.end()) found->second->protection|=bit;
    }
    const u8 mask=selection::maskAt(plan,l,ix,iz);
    if (!mask) return;
    for (int child=0;child<4;++child) if (mask&(1U<<child))
      self(self,l-1,2*ix+(child&1),2*iz+(child>>1));
  };
  for (int z=0;z<rootsPerAxis;++z)
    for (int x=0;x<rootsPerAxis;++x)
      if (plan.masks.count(selection::nodeKey(RootLevel,x,z)))
        mark(mark,RootLevel,x,z);
}

void Runtime::releaseInactiveRoots(const Vec4& eye,const int rootsPerAxis) {
  auto clear=[&](auto&& self,const int l,const int ix,const int iz)->void {
    if (l<0) return;
    const auto found=cache.find(nodeKey(l,ix,iz));
    if (found!=cache.end())
      found->second->protection&=static_cast<u8>(~ActiveProtection);
    const u8 mask=selection::maskAt(selectionPlan,l,ix,iz);
    if (!mask) return;
    for (int child=0;child<4;++child) if (mask&(1U<<child))
      self(self,l-1,2*ix+(child&1),2*iz+(child>>1));
  };
  for (int z=0;z<rootsPerAxis;++z)
    for (int x=0;x<rootsPerAxis;++x)
      if (selectionPlan.masks.count(selection::nodeKey(RootLevel,x,z)) &&
          dist2(RootLevel,x,z,eye)>horizonSquared)
        clear(clear,RootLevel,x,z);
}

bool Runtime::logicalSlotAvailable(const uint64_t key) const {
  if (cache.find(key)!=cache.end()) return true;
  if (cache.size()<config.logicalTileSlots) return true;
  for (const auto& entry:cache)
    if (!entry.second->protection && !entry.second->onStack) return true;
  return false;
}

bool Runtime::coarsenActiveForCapacity(const int rootsPerAxis) {
  const bool changed=selection::coarsenObsoleteReadyBranch(
      selectionPlan,pendingPlan,rootsPerAxis,enabledLevels,
      [&](const int l,const int ix,const int iz) {
        const auto found=cache.find(nodeKey(l,ix,iz));
        return found!=cache.end() && found->second->nativeReady;
      });
  if (!changed) return false;
  clearProtection(Runtime::ActiveProtection);
  std::copy(selectionPlan.selected.begin(),selectionPlan.selected.end(),
            selected.begin());
  admittedChildren=selectionPlan.admittedChildren;
  markPlanProtection(selectionPlan,rootsPerAxis,Runtime::ActiveProtection);
  selectionChanged=true;
  return true;
}

bool Runtime::trimPreparedNode(selection::Plan& plan,const int l,
                               const int ix,const int iz) {
  if (l<0) return true;
  const u8 mask=selection::maskAt(plan,l,ix,iz);
  bool ownReady=true;
  if (l<enabledLevels) {
    const auto found=cache.find(nodeKey(l,ix,iz));
    ownReady=found!=cache.end() && found->second->nativeReady;
  }
  if (!ownReady) return false;
  if (!mask) return true;
  u8 preparedMask=0;
  for (int child=0;child<4;++child) if (mask&(1U<<child))
    if (trimPreparedNode(plan,l-1,2*ix+(child&1),
                         2*iz+(child>>1)))
      preparedMask|=static_cast<u8>(1U<<child);
  if (preparedMask!=mask) {
    ++last.prepareTrimmed;
    selection::clearDescendants(plan,l,ix,iz);
    plan.masks[selection::nodeKey(l,ix,iz)]=0;
  }
  return true;
}

CornerWeights Runtime::detailWeights(int level,int ix,int iz,const Vec4& eye,const SurfaceGrid& raw) const {
  const std::array<float,4> heights={
      raw[0].height,raw[8].height,raw[72].height,raw[80].height};
  auto weights=selection::detailWeights(level,ix,iz,
      selection::Eye{eye.x,eye.y,eye.z},heights,enabledLevels,
      splitSquared,inverseBand);
  if (!config.morph) weights.fill(selection::FullDetail);
  selection::zeroCorners(weights,
      selection::coarseCornerMask(selectionPlan,level,ix,iz));
  return weights;
}

bool Runtime::preparePlanNode(const selection::Plan& plan,int l,int ix,int iz,
                              StaticPipeline& pipe) {
  if (l < 0) return true;
  const u8 mask=selection::maskAt(plan,l,ix,iz);
  if (l >= enabledLevels) {
    if (!mask) return true;
    for (int child=0;child<4;++child) if (mask&(1U<<child))
      if (!preparePlanNode(plan,l-1,2*ix+(child&1),
                           2*iz+(child>>1),pipe)) return false;
    return true;
  }
  const uint64_t key=nodeKey(l,ix,iz);
  if (!logicalSlotAvailable(key)) {
    ++last.prepareSlotRejects;
    slotPressure=true;
    return false;
  }
  auto* tileSlot=acquire(key,pipe);
  if (!tileSlot) return false;
  auto& tile=*tileSlot;
  tile.protection|=PendingProtection;
  tile.onStack=true;
  const bool ready=prepareTile(l,ix,iz,pipe);
  if (!ready) {
    tile.onStack=false;
    return false;
  }
  if (mask) for (int child=0;child<4;++child)
    if (mask&(1U<<child)) {
      if (!preparePlanNode(plan,l-1,2*ix+(child&1),
                           2*iz+(child>>1),pipe)) {
        tile.onStack=false;
        return false;
      }
    }
  tile.onStack=false;
  return true;
}

bool Runtime::preparePendingPlan(StaticPipeline& pipe,int rootsPerAxis) {
  if (!pendingSelection) return true;
  // All slots are protected and the published plan has no ready coarsening.
  // A new eye/source/settings key, a protection change or a freshly prepared
  // native surface wakes this candidate. Time alone cannot free a slot.
  if (pendingCapacityBlocked) return false;
  const u32 prepareStart=ticks();
  ++last.prepareCalls;
  const auto done=[&](const bool result) {
    last.prepareTicks+=ticks()-prepareStart;
    return result;
  };
  const auto& order=pendingPlan.rootOrder;
  const int count=rootsPerAxis*rootsPerAxis;
  if (static_cast<int>(order.size())!=count) {
    ++last.prepareFailures;
    return done(false);
  }
  const u32 nativeBefore=last.nativePrepared;
  bool allPrepared=true;
  for (const int linear:order) {
    const int x=linear%rootsPerAxis,z=linear/rootsPerAxis;
    if (!pendingPlan.masks.count(selection::nodeKey(RootLevel,x,z))) continue;
    ++last.prepareRootVisits;
    if (!preparePlanNode(pendingPlan,RootLevel,x,z,pipe)) {
      ++last.prepareFailures;
      // Only a proven logical-slot admission failure may alter the published
      // plan. Coarsening lands on an already native-ready active parent and
      // is validated as a complete balanced plan before protection changes;
      // page misses and prepare-budget misses retain the old coverage.
      if (slotPressure && !coarsenActiveForCapacity(rootsPerAxis) &&
          last.nativePrepared==nativeBefore)
        pendingCapacityBlocked=true;
      allPrepared=false;
      break;
    }
  }
  if (allPrepared) {
    // buildInto already balanced this exact plan. Avoid copying and
    // rebalancing it a second time on the common settled/moving path.
    pendingComplete=true;
    return done(true);
  }
  // No new native surface became available in this grant. The previously
  // published prepared subset is still authoritative; avoid copying,
  // trimming and rebalancing the same hierarchy again until preparation makes
  // measurable progress.
  if (last.nativePrepared==nativeBefore) {
    ++last.prepareNoProgress;
    return done(false);
  }
  readyPlan=pendingPlan;
  bool rootsReady=true;
  for (int z=0;z<rootsPerAxis;++z)
    for (int x=0;x<rootsPerAxis;++x)
      if (readyPlan.masks.count(selection::nodeKey(RootLevel,x,z)) &&
          !trimPreparedNode(readyPlan,RootLevel,x,z))
        rootsReady=false;
  if (!rootsReady) {
    ++last.prepareFailures;
    return done(false);
  }
  if (readyPlan.masks==selectionPlan.masks) return done(false);
  selection::balance(readyPlan,rootsPerAxis,enabledLevels);
  pendingComplete=allPrepared && readyPlan.masks==pendingPlan.masks;
  return done(true);
}

void Runtime::buildStrips() {
  for (unsigned mask=0;mask<AllQuadrants;++mask) {
    auto& strip=strips[mask];
    int run=0;
    auto put=[&](u8 id) {
      TYRA_ASSERT(strip.count<static_cast<int>(Geometry::Capacity),"Heightfield strip capacity");
      strip.byteOffsets[strip.count]=static_cast<u16>(id*sizeof(SurfaceVertex));
      strip.ids[strip.count++]=id;
      ++run;
    };
    auto repeat=[&](int count) {while (count--) put(strip.ids[strip.count-1]);};
    for (int z=0;z<8;++z) for (int x=0;x<8;) {
      auto hole=[&](int col){return mask&(1U<<((z/QuadrantCells)*2+col/QuadrantCells));};
      while (x<8 && hole(x)) ++x;
      if (x==8) break;
      const int from=x;
      while (x<8 && !hole(x)) ++x;
      const int count=2*(x-from+1);
      if (run && run+2+count>PackageVertices) {
        repeat(PackageVertices-run);run=0;
      }
      if (run) {repeat(1);put(z*9+from);}
      for (int col=from;col<=x;++col) {put(z*9+col);put((z+1)*9+col);}
    }
    repeat((3-run%3)%3);
    TYRA_ASSERT(strip.count%3==0,"Heightfield strip length");
  }
}

void Runtime::pack(Geometry& tile,int l,int ix,int iz,u8 mask,bool fresh,
                   StaticPipeline& pipe,StaPipInfoBag& info) {
  const bool topology=tile.packedMask!=mask;
  const bool bankValid=tile.bank && owns(tile,*tile.bank);
  if (!topology && bankValid && tile.packedSurface==tile.surfaceVersion) return;
  const u32 packStart=ticks();
  const bool repack=!fresh;
  auto& bank=acquireBank(tile,pipe);
  if (bank.pendingEpoch==fenceEpoch) fence(pipe);
  const auto& strip=strips[mask];
  const auto& gridData=tile.surface();
  if (topology) {
    const float spacing=SampleSpacing*stride(l);
    const float left=world(ix*span(l)),top=world(iz*span(l));
    for (int i=0;i<strip.count;++i) {
      const auto id=strip.ids[i];
      bank.xyz[i].set(left+(id%9)*spacing,0,top+(id/9)*spacing,1.f);
      bank.colors[i].a=128.f;
    }
    tile.packedMask=mask;
    tile.color.many=bank.colors.data();tile.color.contentVersion=&tile.version;
    auto& bag=tile.bag;bag.info=&info;bag.color=&tile.color;bag.vertices=bank.xyz.data();
    bag.count=strip.count;bag.packageSize=PackageVertices;bag.stripped=true;
    bag.contentVersion=&tile.version;bag.immutableStreams=false;
  }
  packStripVu(gridData,strip.byteOffsets.data(),strip.count,
              bank.xyz.data(),bank.colors.data());
  tile.bag.bboxVersion=tile.version=++version;
  tile.packedSurface=tile.surfaceVersion;
  last.written+=strip.count;
  ++last.packWrites;
  last.packTicks+=ticks()-packStart;
  if (repack) ++last.surfaceRepacks;
  last.rebuilt=last.packWrites;
}

bool Runtime::renderTree(int l,int ix,int iz,Geometry* parent,const Vec4& eye,const Range rootBounds,
                         const Plane* planes,StaticPipeline& pipe,StaPipInfoBag& info) {
  if (cullaudit::enabled) ++cullaudit::fields[cullaudit::Walk];
  if (l==RootLevel && dist2(l,ix,iz,eye)>horizonSquared) return false;
  const auto found=selectionPlan.masks.find(nodeKey(l,ix,iz));
  // A root absent from the published plan is still pending (or outside the
  // previous horizon). Do not allocate a speculative root merely because the
  // outer loop walks the fixed world grid; the parent/previous plan remains
  // the coverage source until this root is published.
  if (l==RootLevel && found==selectionPlan.masks.end()) return false;
  const u8 mask=found==selectionPlan.masks.end()?0:found->second;
  if (l>=enabledLevels && !mask) return false;
  const int width=span(l);
  if (planes) {
    // The closed 64 m extrema blocks align with the coarsest vertex grid.
    // Every finer triangle and every blend with its parent stays in those
    // extrema. This includes the resident-horizon fallback at page seams.
    const Range localBounds=l==RootLevel ? rootBounds : f.range(l,ix,iz);
    const Vec4 lo(world(ix*width),localBounds.lo-.1f,world(iz*width));
    const Vec4 hi(world((ix+1)*width),localBounds.hi+.1f,world((iz+1)*width));
    const auto visibility=CoreBBox::frustumCheckAABB(planes,lo,hi);
    if (cullaudit::enabled) {
      ++cullaudit::fields[cullaudit::Tested];
      ++cullaudit::fields[visibility==OUTSIDE_FRUSTUM ? cullaudit::Outside :
          visibility==IN_FRUSTUM ? cullaudit::Inside : cullaudit::Intersect];
    }
    // A culled child is still available. Keep its parent quadrant masked:
    // replacing it with coarse geometry would bypass the planned edge stitch.
    if (visibility==OUTSIDE_FRUSTUM) {
      if(h2trace::base)h2trace::culled(l,ix,iz,localBounds.lo,localBounds.hi);
      return true;
    }
    if (visibility==IN_FRUSTUM) planes=nullptr;
  }
  u8 effectiveMask=mask;
  bool childRendered=false;
  auto renderChildren=[&](Geometry* coarse) {
    for (int child=0;child<4;++child) if (effectiveMask&(1U<<child)) {
      const bool rendered=renderTree(l-1,2*ix+(child&1),2*iz+(child>>1),coarse,
                                     eye,rootBounds,planes,pipe,info);
      childRendered|=rendered;
      if (!rendered) effectiveMask&=static_cast<u8>(~(1U<<child));
    }
  };
  if (l>=enabledLevels) {
    // Keep subdividing inside the original radii. A disabled node needs no mesh.
    renderChildren(nullptr);
    return effectiveMask!=0;
  }
  const int quadrant=(ix&1)+2*(iz&1);
  const uint64_t key=nodeKey(l,ix,iz);
  auto* tileSlot=acquire(key,pipe);
  if (!tileSlot) {
    ++last.prepareFallbacks;
    return false;
  }
  auto& tile=*tileSlot;
  tile.onStack=true;
  const bool surfaceFresh=!tile.surfaceVersion;
  bool refresh=streamSource.tileRevision && tile.nativeReady &&
      tile.dataRevision!=streamSource.tileRevision(streamSource.user,l,ix,iz);
  if (refresh && l < enabledLevels && streamSource.state &&
      streamSource.state(streamSource.user,l,ix,iz)!=PageState::Ready) {
    // The old surface is valid while the owner is queued again. The planner
    // owns the request; render must not repeatedly evict/re-request it.
    refresh=false;
  }
  const u32 oldDataRevision=tile.dataRevision;
  if (!prepareTile(l,ix,iz,pipe)) {
    tile.onStack=false;
    return false;
  }
  const bool refreshed=refresh && tile.dataRevision!=oldDataRevision;
  constexpr CornerWeights full={FullDetail,FullDetail,FullDetail,FullDetail};
  const bool entered=surfaceFresh || tile.lastSeen!=frame-1;
  if (entered) {
    const int baseX=ix*span(l),baseZ=iz*span(l),step=span(l);
    for (unsigned k=0;k<4;++k)
      tile.transitionCorners[k]=morphVertexStart(
          baseX+(k&1)*step,baseZ+(k>>1)*step);
  } else if ((frame&31U)==0) {
    // Keep shared lattice epochs alive for long-lived visible neighbours
    // without touching the map for every corner on every frame.
    keepMorphCorners(l,ix,iz);
  }
  bool temporal=false;
  if (parent) for (const auto start:tile.transitionCorners)
    temporal|=start && frame-start<TemporalMorphFrames;
  auto target=detailWeights(l,ix,iz,eye,tile.native);
  if (parent) {
    const u8 parentMask=selection::maskAt(selectionPlan,l+1,ix/2,iz/2);
    auto stitch=selection::parentCoarseCornerMask(quadrant,parentMask);
    // A temporal parent still contributes the actually displayed coarse
    // contact mask. Do not blanket-zero the child: the shared corner epochs
    // already ramp the parent source, while only real coarse contacts need
    // endpoint stitching.
    if (temporal && !parent->full)
      stitch|=selection::parentCoarseCornerMask(quadrant,parentMask);
    selection::zeroCorners(target,stitch);
  }
  CornerWeights weights=target;
  if (temporal && config.morph) {
    for (unsigned k=0;k<weights.size();++k) {
      const unsigned age=std::min<unsigned>(
          TemporalMorphFrames,frame-tile.transitionCorners[k]);
      weights[k]=static_cast<u16>(
          (static_cast<unsigned>(target[k])*age)/TemporalMorphFrames);
    }
  }
  // The top selected level has no parent surface to morph against. It is
  // always native detail, even if an unusual distance configuration asks for
  // a partial weight there.
  if (!parent) weights=full;
  const u32 dependency=(weights==full || !parent)?0:parent->surfaceVersion;
  if (surfaceFresh || refreshed || weights!=tile.weights || dependency!=tile.parentVersion) {
    tile.weights=weights;tile.full=weights==full;tile.parentVersion=dependency;
    if (!tile.full && parent) {
      ++last.morphUpdates;
      const u32 morphStart=ticks();
      morphGrid(parent->surface(),quadrant,tile.native,weights,tile.blended);
      last.morphTicks+=ticks()-morphStart;
    }
    tile.surfaceVersion=++version;
  }
  tile.lastSeen=frame;
  renderChildren(&tile);
  if (effectiveMask!=AllQuadrants) {
    cullaudit::submit(tile,effectiveMask);
    pack(tile,l,ix,iz,effectiveMask,surfaceFresh,pipe,info);
    if(h2trace::base){
      auto b=f.range(l,ix,iz);
      h2trace::capture(l,ix,iz,effectiveMask,tile,strips[effectiveMask],b.lo,b.hi);
    }
    if(!tile.lastDrawFrame){
      ++last.firstDraws;
      last.maxReadyAge=std::max(last.maxReadyAge,uint32_t(frame-tile.preparedAt));
    }else if(tile.lastDrawFrame+1<frame){
      ++last.returnHits;
      last.maxReturn=std::max(last.maxReturn,uint32_t(frame-tile.lastDrawFrame));
    }
    if(tile.full)last.fullTris+=32*(4-__builtin_popcount(unsigned(effectiveMask)));
    if(h2trace::details)h2trace::publish(l,ix,iz,effectiveMask,tile);
    tile.lastDrawFrame=frame;
    tile.bag.cacheWholeBody=unchangedDraws==ReplayDelay;
    tile.pinnedBatch=batchId;draws.push_back(&tile);++last.drawn[l];
    const unsigned missing =
        4u - __builtin_popcount(static_cast<unsigned>(effectiveMask));
    const unsigned edge=QuadrantCells*stride(l);
    last.coverage[l]+=l ? missing*edge*edge : Cells*Cells;
    last.records+=tile.bag.count;
    last.packets+=(tile.bag.count+PackageVertices-1)/PackageVertices;
    last.lodTris[l]+=32*missing;
    last.triangles+=2*(Cells*Cells-QuadrantCells*QuadrantCells*__builtin_popcount(static_cast<unsigned>(effectiveMask)));
  }
  tile.onStack=false;
  return childRendered || effectiveMask!=AllQuadrants;
}

bool Runtime::renderedSurfaceHeight(const Geometry& tile, const int l,
                                    const int ix, const int iz,
                                    const float worldX, const float worldZ,
                                    float& metres) const {
  if (!tile.surfaceVersion) return false;
  const float spacing = SampleSpacing * stride(l);
  const float left = world(ix * span(l));
  const float top = world(iz * span(l));
  const float fx = std::clamp((worldX - left) / spacing, 0.0F, 8.0F);
  const float fz = std::clamp((worldZ - top) / spacing, 0.0F, 8.0F);
  const int cellX = std::min(7, std::max(0, static_cast<int>(fx)));
  const int cellZ = std::min(7, std::max(0, static_cast<int>(fz)));
  const float u = fx - static_cast<float>(cellX);
  const float v = fz - static_cast<float>(cellZ);
  const auto& grid = tile.surface();
  const auto& a = grid[9 * cellZ + cellX];
  const auto& b = grid[9 * cellZ + cellX + 1];
  const auto& c = grid[9 * (cellZ + 1) + cellX];
  const auto& d = grid[9 * (cellZ + 1) + cellX + 1];
  // pack() emits the same two triangles per lattice cell. Match its diagonal
  // so the shadow follows the exact surface used by the GS rather than a
  // second bilinear interpolation that can cross a morph seam.
  if (u + v <= 1.0F)
    metres = a.height + u * (b.height - a.height) +
             v * (c.height - a.height);
  else
    metres = d.height + (1.0F - u) * (c.height - d.height) +
             (1.0F - v) * (b.height - d.height);
  return true;
}

bool Runtime::renderedHeight(const float worldX, const float worldZ,
                             float& metres) const {
  const float rootWidth = SampleSpacing * span(RootLevel);
  const int roots = grid(RootLevel);
  const int rootX = worldX == -Origin ? roots-1 : static_cast<int>(std::floor((worldX - Origin) / rootWidth));
  const int rootZ = worldZ == -Origin ? roots-1 : static_cast<int>(std::floor((worldZ - Origin) / rootWidth));
  if (rootX < 0 || rootZ < 0 || rootX >= roots || rootZ >= roots) return false;

  // Search the resident geometry from finest to coarsest. The plan map is a
  // topology description and may omit a leaf or retain a prepared fallback,
  // while lastDrawFrame and packedMask describe what was submitted this
  // frame. A set bit means the corresponding quadrant was replaced by a
  // child, so this tile cannot be the receiver for the queried point.
  for (int l = 0; l <= RootLevel; ++l) {
    const float tileWidth = SampleSpacing * span(l);
    const int ix = worldX == -Origin ? grid(l)-1 : static_cast<int>(std::floor((worldX - Origin) / tileWidth));
    const int iz = worldZ == -Origin ? grid(l)-1 : static_cast<int>(std::floor((worldZ - Origin) / tileWidth));
    if (ix < 0 || iz < 0 || ix >= grid(l) || iz >= grid(l)) continue;
    const auto found = cache.find(nodeKey(l, ix, iz));
    if (found == cache.end()) continue;
    const Geometry& tile = *found->second;
    if (tile.lastDrawFrame != frame || tile.packedMask < 0) continue;
    const float left = world(ix * span(l));
    const float top = world(iz * span(l));
    const unsigned quadrant =
        static_cast<unsigned>((worldX >= left + tileWidth * 0.5F ? 1 : 0) +
                               (worldZ >= top + tileWidth * 0.5F ? 2 : 0));
    if (tile.packedMask & (1U << quadrant)) continue;
    if (renderedSurfaceHeight(tile, l, ix, iz, worldX, worldZ, metres))
      return true;
  }
  return false;
}
}  // namespace

void setStreamingSource(const StreamingSource& source) {
  streamSource=source;
}

const StreamingSource& streamingSource() {
  return streamSource;
}

void setOuterDistance(float metres) {
  if (!scene) return;
  scene->config.outerDistance=std::clamp(metres,144.0F,4096.0F);
  scene->updateLodSettings();
}

void setHorizonDistance(float metres) {
  if (!scene) return;
  scene->config.horizonDistance=std::clamp(metres,144.0F,8192.0F);
  scene->updateLodSettings();
}
void setDiagnosticMinimumLevel(int level) {
  if (!scene) return;
  const int value=std::clamp(level,-1,RootLevel);
  if (scene->diagnosticMinimumLevel==value) return;
  scene->diagnosticMinimumLevel=value;
  scene->lodChanged=true;
  scene->pendingRootsPerAxis=-1;
}
int diagnosticMinimumLevel() {
  return scene?scene->diagnosticMinimumLevel:-1;
}
void setSelectionAuditEnabled(bool enabled) {
  if (scene) scene->selectionAuditEnabled=enabled;
}
bool selectionAuditEnabled() {
  return scene && scene->selectionAuditEnabled;
}
unsigned outerDistance() { return scene?static_cast<unsigned>(scene->config.outerDistance):0; }
unsigned horizonDistance() { return scene?static_cast<unsigned>(scene->config.horizonDistance):0; }

bool load(const Config& config) {
  if (scene) return true;
  auto s=std::make_unique<Runtime>(config);
  if (!loadField(s->f)) return false;
  s->banks.reserve(s->config.expandedBufferSlots);
  s->draws.reserve(s->config.expandedBufferSlots);
  s->cache.reserve(s->config.logicalTileSlots);
  s->rangeSteps=config.steps;
  s->buildStrips();
  s->updateLodSettings();
  s->last.assetBytes=s->f.bytes;
  scene=s.release();
  return true;
}
float height(float worldX,float worldZ) {
  if (!scene) return 0.f;
  const auto result=sample(worldX,worldZ,0);
  return result.height;
}
HeightSample sample(float worldX,float worldZ,uint8_t requestedLevel) {
  HeightSample result{};
  if (!scene) return result;
  const float fx=std::clamp((worldX-Origin)/SampleSpacing,0.f,float(Side));
  const float fz=std::clamp((worldZ-Origin)/SampleSpacing,0.f,float(Side));
  const int x=std::min(Side-1,static_cast<int>(fx));
  const int z=std::min(Side-1,static_cast<int>(fz));
  const float u=fx-x,v=fz-z;
  uint8_t levels[4]{};
  const float a=scene->f.sample(requestedLevel,x,z,&levels[0]);
  const float b=scene->f.sample(requestedLevel,x+1,z,&levels[1]);
  const float c=scene->f.sample(requestedLevel,x,z+1,&levels[2]);
  const float d=scene->f.sample(requestedLevel,x+1,z+1,&levels[3]);
  result.ready=true;
  result.sourceLevel=levels[0];
  for (const auto level:levels) {
    result.sourceLevel=std::max(result.sourceLevel,level);
    result.ready&=level<=requestedLevel;
  }
  if (u+v<=1.f) {
    result.height=a+u*(b-a)+v*(c-a);
  } else {
    result.height=d+(1.f-u)*(c-d)+(1.f-v)*(b-d);
  }
  return result;
}
bool renderedHeight(float worldX, float worldZ, float& metres) {
  return scene && scene->renderedHeight(worldX, worldZ, metres);
}
const Stats& stats() {return scene?scene->last:emptyStats;}
void updateLodInput(const LodButtons& held, bool gameplayOwnsPad) {
  if (!scene) return;
  auto& s=*scene;
  // The same key can arrive on the emulated pad and USB in different frames.
  // Take one edge from their merged held state, including across menu ownership.
  const LodButtons previous=s.previousButtons;
  s.previousButtons=held;
  if (!gameplayOwnsPad) return;
  const int rangeStep=(held.rangeUp && !previous.rangeUp) - (held.rangeDown && !previous.rangeDown);
  const int levelStep=(held.restoreLevel && !previous.restoreLevel) - (held.removeLevel && !previous.removeLevel);
  if (!rangeStep && !levelStep) return;
  const int range=std::clamp(s.rangeSteps+rangeStep,0,MaxRangeSteps);
  const int levels=std::clamp(s.enabledLevels+levelStep,0,LevelCount);
  if (range!=s.rangeSteps || levels!=s.enabledLevels) {
    s.rangeSteps=range;
    s.enabledLevels=levels;
    s.updateLodSettings();
  }
}
const char* lodLabel() {return scene?scene->lodText:"";}
void draw(StaticPipeline& pipe,StaPipInfoBag& info,const Vec4& eye,const Plane* planes) {
  if (!scene) return;
  auto& s=*scene;const u32 start=ticks();
  // The GS must interpolate the same vertex colors as the parent triangle.
  s.terrainInfo=info;
  s.terrainInfo.shadingType=TyraShadingGouraud;
  const bool reusedStreams=s.last.packWrites==0;
  // A bounded prepare/readiness miss is itself a reason to rebuild the plan.
  // Without this retry, a camera that remains still would preserve the first
  // partial plan forever. The root cursor rotates the work so late roots get
  // a fair chance under the small per-frame preparation budget.
  const bool retrySelection=s.last.prepareFallbacks || s.last.readinessFallbacks;
  auto& m=s.last;m={};m.assetBytes=s.f.bytes;
  if (retrySelection) ++m.pendingRetries;
  s.overflowPrepares=0;
  s.nativeFrameTicks=0;
  s.slotPressure=false;
  ++s.frame;s.draws.clear();
  const uint32_t currentRevision=streamSource.revision ?
      streamSource.revision(streamSource.user) : s.sourceRevision;
  const bool requestChanged=s.lodChanged || currentRevision!=s.sourceRevision ||
      eye.x!=s.previousEye.x || eye.y!=s.previousEye.y || eye.z!=s.previousEye.z ||
      retrySelection;
  const int rootsPerAxis=s.enabledLevels?grid(RootLevel):0;
  // Roots that are already outside the new horizon cannot be drawn by the
  // current frame's horizon test. Release only those protections so a nearby
  // pending root can fit without evicting coverage still visible to the eye.
  s.releaseInactiveRoots(eye,rootsPerAxis);
  // Replaying a complete VIF packet pays off when the same strips survive.
  // Motion or a recent stream rewrite keeps the existing package-only path.
  s.unchangedDraws=(!requestChanged && reusedStreams)
      ? std::min(s.unchangedDraws+1U,Runtime::ReplayDelay) : 0U;

  // Build only the requested candidate. If the source publishes another
  // revision while it is warming, rebuild it; otherwise continue preparing
  // the same plan instead of repeatedly allocating and discarding topology.
  const bool pendingKeyChanged=s.pendingSelection &&
      (s.pendingRevision!=currentRevision || s.pendingRootsPerAxis!=rootsPerAxis ||
       eye.x!=s.pendingEye.x || eye.y!=s.pendingEye.y || eye.z!=s.pendingEye.z);
  uint32_t planTicks=0;
  if ((requestChanged && !s.pendingSelection) || pendingKeyChanged) {
    m.cancelled=pendingKeyChanged;
    if (pendingKeyChanged) s.clearProtection(Runtime::PendingProtection);
    const int rootCount=rootsPerAxis*rootsPerAxis;
    if (retrySelection && !s.pendingSelection && rootCount>0)
      s.rootCursor=(s.rootCursor+1U)%static_cast<unsigned>(rootCount);
    const u32 planStart=ticks();
    s.rebuildSelection(s.pendingPlan,eye,rootsPerAxis);
    planTicks=ticks()-planStart;
    s.pendingSelection=true;
    s.pendingComplete=false;
    s.pendingEye=eye;
    s.pendingRevision=currentRevision;
    s.pendingRootsPerAxis=rootsPerAxis;
  }

  // Selection planning is not part of the native grant. Prepare the candidate
  // with the same native routine as drawing, prune any branch whose complete
  // sibling group is not ready, and publish that balanced prepared snapshot
  // atomically. A child can therefore never appear halfway through a frame.
  s.prepareStart=ticks();
  bool published=false;
  bool completed=false;
  if (s.pendingSelection) {
    if (s.preparePendingPlan(pipe,rootsPerAxis)) {
      if (s.pendingComplete) {
        if (s.pendingPlan.masks!=s.selectionPlan.masks) {
          s.publishSelection(std::move(s.pendingPlan));
          s.clearProtection(Runtime::ActiveProtection);
          s.markPlanProtection(s.selectionPlan,rootsPerAxis,
                               Runtime::ActiveProtection);
          s.selectionChanged=true;
          published=true;
           ++m.planPublications;
        } else {
          s.selectionChanged=false;
        }
        completed=true;
      } else if (s.readyPlan.masks!=s.selectionPlan.masks) {
        s.publishSelection(std::move(s.readyPlan));
        s.clearProtection(Runtime::ActiveProtection);
        s.markPlanProtection(s.selectionPlan,rootsPerAxis,
                             Runtime::ActiveProtection);
        s.selectionChanged=true;
        published=true;
         ++m.planPublications;
      } else {
        s.selectionChanged=false;
      }
      if (completed) {
        s.pendingSelection=false;
        s.clearProtection(Runtime::PendingProtection);
        s.previousEye=eye;
        s.sourceRevision=currentRevision;
      }
    } else {
      // Continue to draw the last published plan while the candidate gets its
      // next native grant. Its already prepared Geometry records remain cached.
      s.selectionChanged=false;
    }
  } else {
    s.selectionChanged=false;
  }
  std::copy(s.selected.begin(),s.selected.end(),m.selected);
  if (s.pendingSelection)
    std::copy(s.pendingPlan.desired.begin(),s.pendingPlan.desired.end(),m.desired);
  else
    std::copy(s.idealSelected.begin(),s.idealSelected.end(),m.desired);
  cullaudit::plan(s.selectionPlan);
  const u32 visitStart=ticks();
  s.forEachRoot(rootsPerAxis,[&](int x,int z) {
    s.renderTree(RootLevel,x,z,nullptr,eye,s.f.range(RootLevel,x,z),planes,
                 pipe,s.terrainInfo);
  });
  m.visitTicks=ticks()-visitStart;
  s.morphEpochs.collect(s.frame);
  std::copy(m.drawn,m.drawn+LevelCount,m.actual);
  m.activeNodes=static_cast<uint32_t>(s.selectionPlan.masks.size());
  m.replayFrames=s.unchangedDraws;
  m.candidatePatches=s.pendingSelection ? s.pendingPlan.admittedChildren : s.admittedChildren;
  m.prepareBudgetTicks=s.config.prepareBudgetTicks;
  m.planTicks=planTicks;
  m.logicalSlots=static_cast<uint32_t>(s.cache.size());
  m.logicalBytes=m.logicalSlots*static_cast<uint32_t>(sizeof(Geometry));
  m.detailDeferred=s.pendingSelection?1U:0U;
  m.bankCount=s.banks.size();m.bufferBytes=s.bankBytes();
  m.updateTicks=ticks()-start-m.drawTicks;
  s.submit(pipe);
  if (s.lodChanged && published && completed) {
    const auto& drawn=m.drawn;
    TYRA_LOG("FLIGHT_LOD ",s.lodText," tris=",m.triangles," drawn=",
             drawn[0],',',drawn[1],',',drawn[2],',',drawn[3],',',drawn[4],',',drawn[5],',',drawn[6]);
    TYRA_LOG("FLIGHT_POOL cache_miss=",m.cacheMisses," native=",m.nativePrepared,
             " morph=",m.morphUpdates," pack=",m.packWrites," repack=",m.surfaceRepacks,
             " tile_recycle=",
             m.tileRecycles," buffer_recycle=",m.bufferRecycles," fence=",
             m.poolFences," fence_ticks=",m.poolFenceTicks," deferred_submit=",
             m.deferredSubmits);
    s.lodChanged=false;
  }
}

void writeTelemetry(volatile unsigned* row) {
  if (!row) return;
  const auto& m=stats();
  uint32_t desired=0,actual=0,coverage=0;
  for (int l=0;l<LevelCount;++l) {
    desired+=m.desired[l];
    actual+=m.actual[l];
    coverage+=m.coverage[l];
  }
  row[0]=desired;
  row[1]=actual;
  row[2]=coverage;
  row[3]=m.replayFrames;
  row[4]=m.prepareBudgetTicks;
  row[5]=m.prepareFallbacks;
  row[6]=m.readinessFallbacks;
  row[7]=m.agedFallbacks;
  row[8]=m.activeNodes;
  row[9]=m.candidatePatches;
  row[10]=m.cacheMisses;
  row[11]=m.nativePrepared;
  row[12]=m.morphUpdates;
  row[13]=m.packWrites;
  row[14]=m.tileRecycles;
  row[15]=m.bufferRecycles;
}

void writeConfigTelemetry(volatile unsigned* row) {
  if (!row) return;
  if (!scene) {
    for (unsigned i = 0; i < kConfigTelemetryWords; ++i) row[i] = 0;
    return;
  }
  const auto& s = *scene;
  row[0] = static_cast<unsigned>(s.rangeSteps);
  row[1] = static_cast<unsigned>(s.enabledLevels);
  row[2] = s.config.logicalTileSlots;
  row[3] = s.config.expandedBufferSlots;
  row[4] = s.maxVisiblePatches;
  row[5] = s.config.prepareBudgetTicks;
  for (int level = 0; level < LevelCount; ++level) {
    const float nominal = level == RootLevel ? s.config.outerDistance
                                             : SplitDistance[level];
    const float distance = nominal * static_cast<float>(s.rangeSteps) /
                           static_cast<float>(StepsPerUnit);
    row[6 + level] = static_cast<unsigned>(distance * 1000.0F + 0.5F);
  }
  row[14] = static_cast<unsigned>(s.diagnosticMinimumLevel + 1);
}

void writePlanTelemetry(volatile unsigned* row) {
  if (!row) return;
  const auto& m=stats();
  unsigned offset=0;
  const auto put=[&](const auto& values) {
    for (const auto value:values) row[offset++]=value;
  };
  put(m.planAudit.phaseTicks);
  put(m.planAudit.distanceCalls);
  put(m.planAudit.idealVisits);
  row[offset++]=m.planAudit.pendingPops;
  put(m.planAudit.candidateTests);
  put(m.planAudit.acceptedNodes);
  put(m.planAudit.readyTests);
  put(m.planAudit.readyMisses);
  put(m.planAudit.readyTicks);
  row[offset++]=m.planAudit.budgetRejects;
  row[offset++]=m.planAudit.outsideSplitRejects;
  row[offset++]=m.planAudit.balanceRounds;
  row[offset++]=m.planAudit.balanceTargets;
  row[offset++]=m.planAudit.balanceLeaves;
  row[offset++]=m.planAudit.balanceEdges;
  row[offset++]=m.planAudit.rawNodes;
  row[offset++]=m.planAudit.leafCount;
  row[offset++]=m.planAudit.activeNodes;
  row[offset++]=m.planAudit.balanceReused;
  row[offset++]=m.prepareTicks;
  row[offset++]=m.prepareCalls;
  row[offset++]=m.prepareFailures;
  row[offset++]=m.prepareNoProgress;
  row[offset++]=m.prepareRootVisits;
  row[offset++]=m.prepareTrimmed;
  row[offset++]=m.prepareSlotRejects;
  row[offset++]=m.prepareFresh;
  row[offset++]=m.prepareRefresh;
  row[offset++]=m.pendingRetries;
  row[offset++]=m.planPublications;
}
}  // namespace heightflight
