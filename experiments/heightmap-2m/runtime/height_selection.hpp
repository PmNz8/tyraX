#pragma once

// Host-safe quadtree selection shared by the PS2 renderer and the deterministic
// renderer tests.  Keep this header independent of Tyra: the runtime supplies
// the page readiness and conservative height-range queries through Provider.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <unordered_map>
#include <vector>

namespace heightflight::selection {

inline constexpr int LevelCount = 7;
inline constexpr int WorldCells = 512;
inline constexpr float Origin = -512.f, Spacing = 2.f;
inline constexpr int Cells = 8;
inline constexpr int RootLevel = LevelCount - 1;
inline constexpr std::uint8_t AllQuadrants = 0x0f;

struct Eye {
  float x = 0.0F;
  float y = 120.0F;
  float z = 0.0F;
};

// Bounds are in world metres. A provider may return its full conservative
// range while a regional page is missing; that is safe, because it can only
// make a node harder to cull or split.
struct Bounds {
  float low = 120.0F;
  float high = 120.0F;
};

struct Audit {
  enum Phase : unsigned { RootOrder = 0, Ideal = 1, Admission = 2,
                          BalanceSort = 3, BalanceNeighbors = 4,
                          CornerSort = 5, CornerNeighbors = 6,
                          Finalize = 7, PhaseCount = 8 };
  std::array<std::uint32_t, PhaseCount> phaseTicks{};
  std::array<std::uint32_t, PhaseCount> distanceCalls{};
  std::array<std::uint32_t, LevelCount> idealVisits{};
  std::uint32_t pendingPops = 0;
  std::array<std::uint32_t, LevelCount> candidateTests{};
  std::array<std::uint32_t, LevelCount> acceptedNodes{};
  std::array<std::uint32_t, LevelCount> readyTests{};
  std::array<std::uint32_t, LevelCount> readyMisses{};
  std::array<std::uint32_t, LevelCount> readyTicks{};
  std::uint32_t budgetRejects = 0;
  std::uint32_t outsideSplitRejects = 0;
  std::uint32_t balanceRounds = 0;
  std::uint32_t balanceTargets = 0;
  std::uint32_t balanceLeaves = 0;
  std::uint32_t balanceEdges = 0;
  std::uint32_t rawNodes = 0;
  std::uint32_t leafCount = 0;
  std::uint32_t activeNodes = 0;
  std::uint32_t balanceReused = 0;
};

struct Options {
  std::array<float, LevelCount> splitSquared{};
  float horizonSquared = 4096.0F * 4096.0F;
  int enabledLevels = LevelCount;
  std::uint32_t maxChildren = 192;
  // A bounded nearest-camera reserve keeps the low-AGL patch (and its 2:1
  // balancing halo) refinable even when the ordinary 192-child budget is
  // already spent on the active horizon.
  std::uint32_t nearReserve = 320;
  float nearDistanceSquared = 1024.0F * 1024.0F;
  // Root traversal rotates only after a bounded prepare/readiness fallback.
  // This keeps an early 25k-tick budget from starving roots at the end of the
  // 16x16 horizon grid forever.
  std::uint32_t rootCursor = 0;
  // Diagnostic selector control: -1 keeps the normal policy; a non-negative
  // value prevents descent below that geometric level. The audit uses 6 to
  // measure a root-only plan without introducing a second renderer.
  int forcedMinimumLevel = -1;
  using TickFunction = std::uint32_t (*)();
  TickFunction tick = nullptr;
  Audit* audit = nullptr;
};

struct Leaf {
  int level = 0;
  // Coordinates and size are measured in LOD0 cells. A partial parent
  // quadrant therefore has a smaller rectangle but retains the parent's
  // geometric level.
  int x = 0;
  int z = 0;
  int size = 1;
};

struct Pending {
  int level = 0;
  int x = 0;
  int z = 0;
  float distance = 0.0F;
};

struct BalanceEdge {
  int coordinate = 0;
  int start = 0;
  int end = 0;
  std::size_t leaf = 0;
};

struct BalanceTarget {
  int level = 0;
  int x = 0;
  int z = 0;
};

struct Plan {
  std::unordered_map<std::uint64_t, std::uint8_t> masks;
  // A published leaf can sit against a coarser leaf at an edge or only at a
  // diagonal corner.  Keep that relationship next to the published plan so
  // morph weights are derived from the same partition that is rendered, not
  // from an ideal-distance approximation.
  std::unordered_map<std::uint64_t, std::uint8_t> coarseCorners;
  std::array<std::uint32_t, LevelCount> desired{};
  std::array<std::uint32_t, LevelCount> selected{};
  std::uint32_t admittedChildren = 0;
  // Reused host/EE scratch avoids allocator churn when the camera moves.
  std::vector<int> rootOrder;
  std::vector<float> rootDistances;
  std::vector<Pending> pending;
  std::vector<Leaf> leaves;
  std::vector<BalanceEdge> left, right, top, bottom;
  std::vector<BalanceTarget> targets;
  Audit audit{};
  // Retain the previous raw admission masks.  They are only replaced after a
  // new admission pass, so a repeated topology can be compared exactly while
  // the already-published leaves and corner data remain available.
  std::unordered_map<std::uint64_t, std::uint8_t> previousMasks;
  bool balanceIdentity = false;
  int previousRootsPerAxis = 0;
};

inline constexpr int stride(const int level) { return 1 << level; }
inline constexpr int span(const int level) { return Cells * stride(level); }
inline constexpr int grid(const int level) {
  return (WorldCells / Cells) >> level;
}
inline constexpr float world(const int sample) {
  return Origin + Spacing * static_cast<float>(sample);
}
inline constexpr std::uint64_t nodeKey(const int level, const int x,
                                       const int z) {
  return (std::uint64_t(static_cast<unsigned>(level)) << 48) |
         (std::uint64_t(static_cast<unsigned>(z)) << 24) |
         std::uint64_t(static_cast<unsigned>(x));
}

using CornerWeights = std::array<std::uint16_t, 4>;
inline constexpr std::uint16_t FullDetail = 1024;

// This is the distance/height part of the renderer's morph decision.  It is
// intentionally host-safe: the PS2 path calls the same function and only
// adds the published-plan stitch mask afterwards.
inline CornerWeights detailWeights(
    const int level, const int x, const int z, const Eye& eye,
    const std::array<float, 4>& cornerHeights, const int enabledLevels,
    const std::array<float, LevelCount>& splitSquared,
    const std::array<float, LevelCount>& inverseBand) {
  CornerWeights result{FullDetail, FullDetail, FullDetail, FullDetail};
  if (level >= enabledLevels - 1 || level + 1 >= LevelCount) return result;
  const float outer2 = splitSquared[level + 1];
  const float invBand = inverseBand[level + 1];
  const int width = span(level);
  for (int corner = 0; corner < 4; ++corner) {
    const int cornerX = corner & 1;
    const int cornerZ = corner >> 1;
    const float dx = world((x + cornerX) * width) - eye.x;
    const float dz = world((z + cornerZ) * width) - eye.z;
    const float dy = cornerHeights[corner] - eye.y;
    const float t = std::clamp(
        (outer2 - (dx * dx + dy * dy + dz * dz)) * invBand, 0.0F, 1.0F);
    result[corner] = static_cast<std::uint16_t>(
        FullDetail * (t * t * (3.0F - 2.0F * t)) + 0.5F);
  }
  return result;
}

inline void zeroCorners(CornerWeights& weights, const std::uint8_t mask) {
  for (int corner = 0; corner < 4; ++corner)
    if (mask & (1U << corner)) weights[corner] = 0;
}

inline float distanceSquared(const int level, const int x, const int z,
                             const Eye& eye, const Bounds& bounds) {
  const int width = span(level);
  const float left = world(x * width);
  const float top = world(z * width);
  const float size = Spacing * static_cast<float>(width);
  const float dx = std::max(0.0F,
      std::max(left - eye.x, eye.x - left - size));
  const float dy = std::max(0.0F,
      std::max(bounds.low - eye.y, eye.y - bounds.high));
  const float dz = std::max(0.0F,
      std::max(top - eye.z, eye.z - top - size));
  return dx * dx + dy * dy + dz * dz;
}

inline std::uint8_t maskAt(const Plan& plan, const int level, const int x,
                           const int z) {
  if (!level) return 0;
  const auto found = plan.masks.find(nodeKey(level, x, z));
  return found == plan.masks.end() ? 0 : found->second;
}

inline void collectLeaves(const Plan& plan, const int level, const int x,
                          const int z, std::vector<Leaf>& leaves) {
  const std::uint8_t mask = maskAt(plan, level, x, z);
  if (!level || !mask) {
    leaves.push_back(Leaf{level, x * stride(level), z * stride(level),
                          stride(level)});
    return;
  }
  const int childSize = stride(level - 1);
  for (int child = 0; child < 4; ++child) {
    const int childX = x * 2 + (child & 1);
    const int childZ = z * 2 + (child >> 1);
    if (mask & (1U << child)) {
      collectLeaves(plan, level - 1, childX, childZ, leaves);
    } else {
      leaves.push_back(Leaf{level, childX * childSize,
                            childZ * childSize, childSize});
    }
  }
}

inline unsigned popcount(const std::uint8_t value) {
  unsigned count = 0;
  for (std::uint8_t bits = value; bits; bits &= bits - 1) ++count;
  return count;
}

inline void recount(const Plan& plan, const int level, const int x,
                    const int z, const int enabledLevels,
                    std::array<std::uint32_t, LevelCount>& selected) {
  const std::uint8_t mask = maskAt(plan, level, x, z);
  if (level < enabledLevels && mask != AllQuadrants) ++selected[level];
  if (!level || !mask) return;
  for (int child = 0; child < 4; ++child) {
    if (!(mask & (1U << child))) continue;
    recount(plan, level - 1, x * 2 + (child & 1),
            z * 2 + (child >> 1), enabledLevels, selected);
  }
}

inline void recountPublished(Plan& plan, const int rootsPerAxis,
                             const int enabledLevels) {
  plan.selected.fill(0);
  plan.admittedChildren = 0;
  for (const auto& entry : plan.masks) {
    const int level = static_cast<int>(entry.first >> 48);
    if (level) plan.admittedChildren += popcount(entry.second);
  }
  for (int z = 0; z < rootsPerAxis; ++z)
    for (int x = 0; x < rootsPerAxis; ++x) {
      const auto root = plan.masks.find(nodeKey(RootLevel, x, z));
      if (root == plan.masks.end()) continue;
      recount(plan, RootLevel, x, z, enabledLevels, plan.selected);
    }
}

inline void clearDescendants(Plan& plan, const int level, const int x,
                             const int z) {
  if (level <= 0) return;
  const std::uint8_t mask = maskAt(plan, level, x, z);
  for (int child = 0; child < 4; ++child) {
    if (!(mask & (1U << child))) continue;
    clearDescendants(plan, level - 1, x * 2 + (child & 1),
                     z * 2 + (child >> 1));
  }
  plan.masks.erase(nodeKey(level, x, z));
}

inline bool separated(const Leaf& a, const Leaf& b) {
  return a.x + a.size <= b.x || b.x + b.size <= a.x ||
         a.z + a.size <= b.z || b.z + b.size <= a.z;
}

inline bool containsPoint(const Leaf& leaf, const int x, const int z) {
  return x >= leaf.x && x <= leaf.x + leaf.size &&
         z >= leaf.z && z <= leaf.z + leaf.size;
}

inline void rebuildCoarseCorners(Plan& plan, Audit* audit = nullptr,
                                Options::TickFunction tick = nullptr) {
  const std::uint32_t sortStart=tick?tick():0;
  plan.coarseCorners.clear();
  plan.coarseCorners.reserve(plan.leaves.size() + 16);

  // Query sorted boundary intervals instead of comparing every leaf with
  // every other leaf. A fine corner can only meet a coarser tile through one
  // of the four boundary runs that pass through that lattice point.
  const auto edgeOrder=[](const BalanceEdge& left,const BalanceEdge& right) {
    if (left.coordinate!=right.coordinate)
      return left.coordinate<right.coordinate;
    if (left.start!=right.start) return left.start<right.start;
    return left.end<right.end;
  };
  plan.left.clear();plan.right.clear();plan.top.clear();plan.bottom.clear();
  plan.left.reserve(plan.leaves.size());plan.right.reserve(plan.leaves.size());
  plan.top.reserve(plan.leaves.size());plan.bottom.reserve(plan.leaves.size());
  for (std::size_t i=0;i<plan.leaves.size();++i) {
    const auto& leaf=plan.leaves[i];
    plan.left.push_back(BalanceEdge{leaf.x,leaf.z,leaf.z+leaf.size,i});
    plan.right.push_back(BalanceEdge{leaf.x+leaf.size,leaf.z,
                                    leaf.z+leaf.size,i});
    plan.top.push_back(BalanceEdge{leaf.z,leaf.x,leaf.x+leaf.size,i});
    plan.bottom.push_back(BalanceEdge{leaf.z+leaf.size,leaf.x,
                                     leaf.x+leaf.size,i});
  }
  std::sort(plan.left.begin(),plan.left.end(),edgeOrder);
  std::sort(plan.right.begin(),plan.right.end(),edgeOrder);
  std::sort(plan.top.begin(),plan.top.end(),edgeOrder);
  std::sort(plan.bottom.begin(),plan.bottom.end(),edgeOrder);
  if (audit && tick)
    audit->phaseTicks[Audit::CornerSort]+=tick()-sortStart;

  const std::uint32_t neighborStart=tick?tick():0;
  const auto visit=[&](const std::vector<BalanceEdge>& edges,
                       const int coordinate,const int point,
                       const Leaf& fine,const int corner,
                       std::uint8_t& corners) {
    auto cursor=std::lower_bound(edges.begin(),edges.end(),coordinate,
        [](const BalanceEdge& edge,const int value) {
          return edge.coordinate<value;
        });
    for (;cursor!=edges.end() && cursor->coordinate==coordinate;++cursor) {
      if (cursor->start>point) break;
      if (cursor->end<point) continue;
      const auto& coarse=plan.leaves[cursor->leaf];
      if (coarse.level<=fine.level || !separated(fine,coarse)) continue;
      if (containsPoint(coarse,
                        fine.x+(corner&1)*fine.size,
                        fine.z+(corner>>1)*fine.size))
        corners|=static_cast<std::uint8_t>(1U<<corner);
    }
  };
  for (const auto& fine : plan.leaves) {
    if (fine.level >= RootLevel) continue;
    std::uint8_t corners = 0;
    for (int corner=0;corner<4;++corner) {
      const int pointX=fine.x+(corner&1)*fine.size;
      const int pointZ=fine.z+(corner>>1)*fine.size;
      visit(plan.left,pointX,pointZ,fine,corner,corners);
      visit(plan.right,pointX,pointZ,fine,corner,corners);
      visit(plan.top,pointZ,pointX,fine,corner,corners);
      visit(plan.bottom,pointZ,pointX,fine,corner,corners);
    }
    if (corners) {
      const int strideValue = stride(fine.level);
      // A fully refined neighbour has no leaf of its own, but its surface
      // still feeds the next morph. Pin every incident parent at this same
      // lattice point so both sides interpolate from the same coarse edge.
      for (int k=0;k<4;++k) if (corners & (1u<<k)) {
        const int px=fine.x+(k&1)*fine.size, pz=fine.z+(k>>1)*fine.size;
        for(int j=0;j<4;++j){
          const int x=px/strideValue-(j&1), z=pz/strideValue-(j>>1);
          if(x<0 || z<0 || x>=grid(fine.level) || z>=grid(fine.level))continue;
          const auto key=nodeKey(fine.level,x,z);
          if((x==fine.x/strideValue && z==fine.z/strideValue) || plan.masks.count(key))
            plan.coarseCorners[key]|=static_cast<std::uint8_t>(1u<<j);
        }
      }
    }
  }
  if (audit && tick)
    audit->phaseTicks[Audit::CornerNeighbors]+=tick()-neighborStart;
}

inline std::uint8_t coarseCornerMask(const Plan& plan, const int level,
                                     const int x, const int z) {
  const auto found = plan.coarseCorners.find(nodeKey(level, x, z));
  return found == plan.coarseCorners.end() ? 0 : found->second;
}

// If a child is temporarily rendered beside a missing quadrant of its
// parent, its shared endpoint must follow the coarse parent.  Include the
// diagonal quadrant too: a corner-only contact is still a real T-junction.
inline std::uint8_t parentCoarseCornerMask(const int childQuadrant,
                                           const std::uint8_t parentMask) {
  const int childX = childQuadrant & 1;
  const int childZ = childQuadrant >> 1;
  std::uint8_t result = 0;
  for (int corner = 0; corner < 4; ++corner) {
    const int cornerX = corner & 1;
    const int cornerZ = corner >> 1;
    auto missing = [&](const int quadrant) {
      return !(parentMask & (1U << quadrant));
    };
    if (childX != cornerX &&
        missing(cornerX + 2 * childZ))
      result |= static_cast<std::uint8_t>(1U << corner);
    if (childZ != cornerZ &&
        missing(childX + 2 * cornerZ))
      result |= static_cast<std::uint8_t>(1U << corner);
    if (childX != cornerX && childZ != cornerZ && missing(corner))
      result |= static_cast<std::uint8_t>(1U << corner);
  }
  return result;
}

inline bool balance(Plan& plan, const int rootsPerAxis,
                    const int enabledLevels, Audit* audit = nullptr,
                    Options::TickFunction tick = nullptr) {
  // This routine is also used by preparation when it trims an admitted tree.
  // Its output no longer corresponds to the raw admission cached by
  // buildInto, so a later rebuild must not reuse retained leaves/corners.
  plan.balanceIdentity=false;
  bool changed=false;
  const auto edgeOrder=[](const BalanceEdge& left,const BalanceEdge& right) {
    if (left.coordinate!=right.coordinate)
      return left.coordinate<right.coordinate;
    if (left.start!=right.start) return left.start<right.start;
    return left.end<right.end;
  };
  for (int round=0;round<LevelCount;++round) {
    const std::uint32_t roundStart=tick?tick():0;
    if (audit) ++audit->balanceRounds;
    plan.leaves.clear();
    plan.leaves.reserve(plan.masks.size() + 16);
    for (int z = 0; z < rootsPerAxis; ++z)
      for (int x = 0; x < rootsPerAxis; ++x)
        if (plan.masks.count(nodeKey(RootLevel, x, z)))
          collectLeaves(plan, RootLevel, x, z, plan.leaves);
    if (audit) audit->balanceLeaves += static_cast<std::uint32_t>(plan.leaves.size());

    plan.left.clear();plan.right.clear();plan.top.clear();plan.bottom.clear();
    plan.left.reserve(plan.leaves.size());plan.right.reserve(plan.leaves.size());
    plan.top.reserve(plan.leaves.size());plan.bottom.reserve(plan.leaves.size());
    for (std::size_t i=0;i<plan.leaves.size();++i) {
      const auto& leaf=plan.leaves[i];
      plan.left.push_back(BalanceEdge{leaf.x,leaf.z,leaf.z+leaf.size,i});
      plan.right.push_back(BalanceEdge{leaf.x+leaf.size,leaf.z,leaf.z+leaf.size,i});
      plan.top.push_back(BalanceEdge{leaf.z,leaf.x,leaf.x+leaf.size,i});
      plan.bottom.push_back(BalanceEdge{leaf.z+leaf.size,leaf.x,leaf.x+leaf.size,i});
    }
    std::sort(plan.left.begin(),plan.left.end(),edgeOrder);
    std::sort(plan.right.begin(),plan.right.end(),edgeOrder);
    std::sort(plan.top.begin(),plan.top.end(),edgeOrder);
    std::sort(plan.bottom.begin(),plan.bottom.end(),edgeOrder);
    if (audit) audit->balanceEdges +=
        static_cast<std::uint32_t>(plan.leaves.size() * 4U);
    const std::uint32_t neighborStart=tick?tick():0;
    if (audit && tick)
      audit->phaseTicks[Audit::BalanceSort]+=neighborStart-roundStart;
    plan.targets.clear();
    const auto scan=[&](const std::vector<BalanceEdge>& positive,
                        const std::vector<BalanceEdge>& negative) {
      std::size_t p=0,n=0;
      while (p<positive.size() && n<negative.size()) {
        if (positive[p].coordinate<negative[n].coordinate) {++p;continue;}
        if (negative[n].coordinate<positive[p].coordinate) {++n;continue;}
        const int coordinate=positive[p].coordinate;
        std::size_t pp=p,nn=n;
        while (pp<positive.size() && nn<negative.size() &&
               positive[pp].coordinate==coordinate &&
               negative[nn].coordinate==coordinate) {
          const auto& a=plan.leaves[positive[pp].leaf];
          const auto& b=plan.leaves[negative[nn].leaf];
          const int overlap=std::min(positive[pp].end,negative[nn].end)-
              std::max(positive[pp].start,negative[nn].start);
          if (overlap>0 && std::abs(a.level-b.level)>1) {
            const Leaf& fine=a.level<b.level?a:b;
            const Leaf& coarse=a.level<b.level?b:a;
            const int targetLevel=coarse.level-1;
            if (targetLevel>0)
              plan.targets.push_back(BalanceTarget{targetLevel,
                  fine.x/stride(targetLevel),fine.z/stride(targetLevel)});
          }
          if (positive[pp].end<negative[nn].end) ++pp;
          else if (negative[nn].end<positive[pp].end) ++nn;
          else {++pp;++nn;}
        }
        while (p<positive.size() && positive[p].coordinate==coordinate) ++p;
        while (n<negative.size() && negative[n].coordinate==coordinate) ++n;
      }
    };
    scan(plan.right,plan.left); scan(plan.bottom,plan.top);
    if (audit) audit->balanceTargets +=
        static_cast<std::uint32_t>(plan.targets.size());
    if (plan.targets.empty()) {
      if (audit && tick)
        audit->phaseTicks[Audit::BalanceNeighbors]+=tick()-neighborStart;
      break;
    }
    std::sort(plan.targets.begin(),plan.targets.end(),[](const BalanceTarget& a,const BalanceTarget& b) {
      if (a.level!=b.level) return a.level>b.level;
      if (a.z!=b.z) return a.z<b.z;
      return a.x<b.x;
    });
    plan.targets.erase(std::unique(plan.targets.begin(),plan.targets.end(),
        [](const BalanceTarget& a,const BalanceTarget& b) {
          return a.level==b.level && a.x==b.x && a.z==b.z;
        }),plan.targets.end());
    for (const auto& target:plan.targets) {
      const auto targetKey=nodeKey(target.level,target.x,target.z);
      const auto found=plan.masks.find(targetKey);
      if (found==plan.masks.end() || found->second!=0) changed=true;
      clearDescendants(plan,target.level,target.x,target.z);
      plan.masks[targetKey]=0;
    }
    if (audit && tick)
      audit->phaseTicks[Audit::BalanceNeighbors]+=tick()-neighborStart;
  }

  // `plan.leaves` above belongs to the last scan iteration. Recollect after
  // the final simultaneous demotion so corner stitch data exactly matches
  // the plan that will be published.
  const std::uint32_t finalRecollectStart=tick?tick():0;
  plan.leaves.clear();
  plan.leaves.reserve(plan.masks.size() + 16);
  for (int z = 0; z < rootsPerAxis; ++z)
    for (int x = 0; x < rootsPerAxis; ++x)
      if (plan.masks.count(nodeKey(RootLevel, x, z)))
        collectLeaves(plan, RootLevel, x, z, plan.leaves);
  if (audit && tick)
    audit->phaseTicks[Audit::Finalize]+=tick()-finalRecollectStart;
  rebuildCoarseCorners(plan, audit, tick);

  const std::uint32_t recountStart=tick?tick():0;
  recountPublished(plan, rootsPerAxis, enabledLevels);
  if (audit && tick)
    audit->phaseTicks[Audit::Finalize]+=tick()-recountStart;
  return changed;
}

template <typename Provider>
void buildInto(Plan& plan, const Options& options, const Eye& eye,
               const int rootsPerAxis, Provider& provider) {
  const bool previousBalanceIdentity = plan.balanceIdentity;
  const int previousRootsPerAxis = plan.previousRootsPerAxis;
  plan.masks.swap(plan.previousMasks);
  plan.masks.clear();
  plan.desired.fill(0);
  plan.selected.fill(0);
  plan.admittedChildren=0;
  plan.balanceIdentity=false;
  if (rootsPerAxis <= 0 || options.enabledLevels <= 0) {
    plan.previousMasks.clear();
    plan.coarseCorners.clear();
    plan.previousRootsPerAxis=rootsPerAxis;
    plan.leaves.clear();
    plan.left.clear();
    plan.right.clear();
    plan.top.clear();
    plan.bottom.clear();
    plan.targets.clear();
    return;
  }
  Audit* audit=options.audit;
  if (audit) *audit=Audit{};
  unsigned phase=Audit::RootOrder;
  std::uint32_t phaseStart=options.tick?options.tick():0;
  const auto switchPhase=[&](const unsigned next) {
    if (audit && options.tick)
      audit->phaseTicks[phase]+=options.tick()-phaseStart;
    phase=next;
    phaseStart=options.tick?options.tick():0;
  };

  // A split is committed as a complete geometric candidate group. In the
  // common case all four children are candidates; if only two are inside the
  // distance band, those two are still admitted together. A single missing
  // page therefore keeps the parent covering the entire candidate group,
  // preventing staggered sibling arrival and edge cracks.
  const std::uint32_t capacity = std::max<std::uint32_t>(4, options.maxChildren);
  const std::uint32_t nearCapacity = capacity + options.nearReserve;
  struct Child {
    int x = 0;
    int z = 0;
    std::uint8_t bit = 0;
    float distance = 0;
  };

  const auto bounds = [&](const int level, const int x, const int z) {
    return provider.bounds(level, x, z);
  };
  const auto distance = [&](const int level, const int x, const int z) {
    if (audit) ++audit->distanceCalls[phase];
    return distanceSquared(level, x, z, eye, bounds(level, x, z));
  };
  const auto ready = [&](const int level, const int x, const int z) {
    const std::uint32_t start=options.tick?options.tick():0;
    const bool result=provider.ready(level,x,z);
    if (audit) {
      ++audit->readyTests[static_cast<std::size_t>(level)];
      if (!result) ++audit->readyMisses[static_cast<std::size_t>(level)];
      if (options.tick)
        audit->readyTicks[static_cast<std::size_t>(level)]+=options.tick()-start;
    }
    return result;
  };

  auto visitIdeal = [&](auto&& self, const int level, const int x,
                        const int z, const float nodeDistance) -> void {
    if (audit) ++audit->idealVisits[static_cast<std::size_t>(level)];
    if (level == RootLevel && nodeDistance > options.horizonSquared)
      return;
    std::uint8_t mask = 0;
    if (level && level > options.forcedMinimumLevel &&
        nodeDistance < options.splitSquared[level]) {
      for (int childZ = 0; childZ < 2; ++childZ) {
        for (int childX = 0; childX < 2; ++childX) {
          const int ax = x * 2 + childX;
          const int az = z * 2 + childZ;
          const float childDistance=distance(level-1,ax,az);
          if (childDistance < options.splitSquared[level]) {
            mask |= static_cast<std::uint8_t>(
                1U << (2 * childZ + childX));
            self(self, level - 1, ax, az, childDistance);
          }
        }
      }
    }
    if (level < options.enabledLevels && mask != AllQuadrants)
      ++plan.desired[level];
  };

  const int rootCount = rootsPerAxis * rootsPerAxis;
  const std::uint32_t cursor =
      static_cast<std::uint32_t>(rootCount)
          ? options.rootCursor % static_cast<std::uint32_t>(rootCount)
          : 0;
  plan.rootOrder.resize(static_cast<std::size_t>(rootCount));
  plan.rootDistances.resize(static_cast<std::size_t>(rootCount));
  std::iota(plan.rootOrder.begin(), plan.rootOrder.end(), 0);
  for (int linear=0;linear<rootCount;++linear)
    plan.rootDistances[static_cast<std::size_t>(linear)]=distance(
        RootLevel,linear%rootsPerAxis,linear/rootsPerAxis);
  std::sort(plan.rootOrder.begin(), plan.rootOrder.end(), [&](const int left,
                                                    const int right) {
    const float leftDistance = plan.rootDistances[static_cast<std::size_t>(left)];
    const float rightDistance = plan.rootDistances[static_cast<std::size_t>(right)];
    if (leftDistance != rightDistance) return leftDistance < rightDistance;
    // Keep ties deterministic while allowing a fallback frame to make fair
    // progress among equally distant roots.
    return ((left + static_cast<int>(cursor)) % rootCount) <
           ((right + static_cast<int>(cursor)) % rootCount);
  });
  switchPhase(Audit::Ideal);
  for (int n = 0; n < rootCount; ++n) {
    const int linear = plan.rootOrder[static_cast<std::size_t>(n)];
    const int x = linear % rootsPerAxis;
    const int z = linear / rootsPerAxis;
    visitIdeal(visitIdeal, RootLevel, x, z,plan.rootDistances[linear]);
  }
  switchPhase(Audit::Admission);
  for (int n = 0; n < rootCount; ++n) {
    const int linear = plan.rootOrder[static_cast<std::size_t>(n)];
    const int x = linear % rootsPerAxis;
    const int z = linear / rootsPerAxis;
    if (plan.rootDistances[linear] > options.horizonSquared) continue;
    // Keep a visible root as parent coverage even while its own page is
    // queued. Refinement is attempted only after the root reports Ready.
    plan.masks[nodeKey(RootLevel, x, z)] = 0;
  }

  plan.pending.clear();
  plan.pending.reserve(static_cast<std::size_t>(rootCount) + capacity);
  const auto pendingOrder=[](const Pending& left,const Pending& right) {
    if (left.distance!=right.distance) return left.distance>right.distance;
    if (left.level!=right.level) return left.level>right.level;
    if (left.z!=right.z) return left.z>right.z;
    return left.x>right.x;
  };
  const auto canRefine=[&](int level,float d) {
    if (level>0 && level>options.forcedMinimumLevel &&
        d<options.splitSquared[level]) return true;
    if (audit) ++audit->outsideSplitRejects;
    return false;
  };
  for (int n = 0; n < rootCount; ++n) {
    const int linear = plan.rootOrder[static_cast<std::size_t>(n)];
    const int x = linear % rootsPerAxis;
    const int z = linear / rootsPerAxis;
    if (!plan.masks.count(nodeKey(RootLevel, x, z))) continue;
    if (!ready(RootLevel, x, z)) continue;
    if (!canRefine(RootLevel,plan.rootDistances[linear])) continue;
    plan.pending.push_back(Pending{RootLevel, x, z,plan.rootDistances[linear]});
  }
  std::make_heap(plan.pending.begin(),plan.pending.end(),pendingOrder);

  // Best-first refinement spends the bounded admission budget on the
  // player's closest active nodes before distant roots. A depth-first root
  // walk can consume all 192 children on the first root and leave a low-AGL
  // player without LOD0 despite every nearby page being ready.
  while (!plan.pending.empty()) {
    std::pop_heap(plan.pending.begin(),plan.pending.end(),pendingOrder);
    const Pending node=plan.pending.back();
    plan.pending.pop_back();
    if (audit) ++audit->pendingPops;
    std::array<Child, 4> candidates{};
    unsigned candidateCount = 0;
    for (int childZ = 0; childZ < 2; ++childZ) {
      for (int childX = 0; childX < 2; ++childX) {
        const int ax = node.x * 2 + childX;
        const int az = node.z * 2 + childZ;
        if (audit) ++audit->candidateTests[static_cast<std::size_t>(node.level)];
        const float childDistance=distance(node.level-1,ax,az);
        if (childDistance < options.splitSquared[node.level]) {
          candidates[candidateCount++] =
              Child{ax, az, static_cast<std::uint8_t>(
                  1U << (2 * childZ + childX)),childDistance};
        }
      }
    }
    const bool near=node.distance<=options.nearDistanceSquared;
    const std::uint32_t limit=near?nearCapacity:capacity;
    if (!candidateCount || plan.admittedChildren + candidateCount > limit) {
      if (audit) ++audit->budgetRejects;
      continue;
    }

    bool groupReady = true;
    for (unsigned i = 0; i < candidateCount; ++i)
      groupReady &= ready(node.level - 1, candidates[i].x,
                          candidates[i].z);
    if (!groupReady) {
      continue;
    }

    std::uint8_t mask = 0;
    for (unsigned i = 0; i < candidateCount; ++i) {
      mask |= candidates[i].bit;
      if (!canRefine(node.level-1,candidates[i].distance)) continue;
      plan.pending.push_back(Pending{
          node.level - 1, candidates[i].x, candidates[i].z,
          candidates[i].distance});
      std::push_heap(plan.pending.begin(),plan.pending.end(),pendingOrder);
    }
    plan.masks[nodeKey(node.level, node.x, node.z)] = mask;
    if (audit) ++audit->acceptedNodes[static_cast<std::size_t>(node.level)];
    plan.admittedChildren += candidateCount;
  }
  if (audit) audit->rawNodes=static_cast<std::uint32_t>(plan.masks.size());
  switchPhase(Audit::BalanceSort);
  if (previousBalanceIdentity && previousRootsPerAxis == rootsPerAxis &&
      plan.masks == plan.previousMasks) {
    // The previous balance pass proved that its final masks were identical to
    // the raw admission.  The exact raw map match therefore means the retained
    // leaves and corner contacts are still valid; only per-frame counters need
    // recounting for the newly selected masks.
    if (audit) audit->balanceReused=1;
    const std::uint32_t recountStart=options.tick?options.tick():0;
    recountPublished(plan, rootsPerAxis, options.enabledLevels);
    if (audit && options.tick)
      audit->phaseTicks[Audit::Finalize]+=options.tick()-recountStart;
    if (audit) {
      audit->leafCount=static_cast<std::uint32_t>(plan.leaves.size());
      audit->activeNodes=static_cast<std::uint32_t>(plan.masks.size());
    }
    plan.previousRootsPerAxis=rootsPerAxis;
    plan.balanceIdentity=true;
    return;
  }

  plan.coarseCorners.clear();
  const bool balanceChanged=balance(plan, rootsPerAxis, options.enabledLevels,
                                   audit, options.tick);
  plan.previousRootsPerAxis=rootsPerAxis;
  plan.balanceIdentity=!balanceChanged;
  if (audit) {
    audit->leafCount=static_cast<std::uint32_t>(plan.leaves.size());
    audit->activeNodes=static_cast<std::uint32_t>(plan.masks.size());
  }
}

template <typename Provider>
Plan build(const Options& options, const Eye& eye, const int rootsPerAxis,
           Provider& provider) {
  Plan plan;
  buildInto(plan, options, eye, rootsPerAxis, provider);
  return plan;
}

}  // namespace heightflight::selection
