#pragma once

// Host-safe liveness policy shared by the PS2 runtime and its adversarial
// tests.  The runtime supplies the native-surface readiness predicate; this
// header owns the topology decision and never changes protection or coverage
// state by itself.

#include "height_selection.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <utility>
#include <vector>

namespace heightflight::selection {

template <typename Ready>
bool coarsenObsoleteReadyBranch(Plan& active, const Plan& pending,
                                const int rootsPerAxis,
                                const int enabledLevels, Ready&& ready) {
  if (rootsPerAxis <= 0 || enabledLevels <= 0) return false;

  const auto pendingCoversCoarse = [&](const int level, const int x,
                                       const int z) {
    if (level < 0 || level > RootLevel) return false;
    // Walk the pending plan from its root towards the active node. A missing
    // child bit means the pending plan retains the ancestor as a leaf, so the
    // active descendants are obsolete. A missing entry or a zero mask at the
    // candidate level has the same meaning.
    for (int current = RootLevel; current >= level; --current) {
      const int shift = current - level;
      const int parentX = x >> shift;
      const int parentZ = z >> shift;
      const auto found = pending.masks.find(
          nodeKey(current, parentX, parentZ));
      if (found == pending.masks.end()) return true;
      const std::uint8_t mask = found->second;
      if (current == level) return mask == 0;
      const int childX = (x >> (current - 1 - level)) & 1;
      const int childZ = (z >> (current - 1 - level)) & 1;
      const std::uint8_t bit = static_cast<std::uint8_t>(
          1U << (2 * childZ + childX));
      if (!(mask & bit)) return true;
    }
    return false;
  };

  const auto planReady = [&](const Plan& plan, const int level,
                             const int x, const int z,
                             const auto& self) -> bool {
    if (level < 0) return true;
    if (level < enabledLevels && !ready(level, x, z)) return false;
    const std::uint8_t mask = maskAt(plan, level, x, z);
    for (int child = 0; child < 4; ++child) {
      if (!(mask & (1U << child))) continue;
      if (!self(plan, level - 1, 2 * x + (child & 1),
                2 * z + (child >> 1), self)) return false;
    }
    return true;
  };

  struct Candidate {
    int level = 0;
    int x = 0;
    int z = 0;
  };
  std::vector<Candidate> candidates;
  candidates.reserve(active.masks.size());
  for (const auto& entry : active.masks) {
    const int level = static_cast<int>(entry.first >> 48);
    if (level <= 0 || level >= enabledLevels || !entry.second) continue;
    const int z = static_cast<int>((entry.first >> 24) & 0xffffffU);
    const int x = static_cast<int>(entry.first & 0xffffffU);
    if (!pendingCoversCoarse(level, x, z)) continue;
    if (!ready(level, x, z)) continue;
    candidates.push_back(Candidate{level, x, z});
  }
  if (candidates.empty()) return false;
  std::sort(candidates.begin(), candidates.end(),
            [](const Candidate& left, const Candidate& right) {
              if (left.level != right.level) return left.level > right.level;
              if (left.z != right.z) return left.z < right.z;
              return left.x < right.x;
            });

  // Apply a bounded batch and balance once. Trying and balancing every
  // candidate independently turns a full-cache refresh into an O(n^2) stall;
  // larger obsolete branches release slots for several descendants at once.
  constexpr std::size_t MaxBatch = 16;
  Plan coarsened = active;
  bool changed = false;
  const std::size_t batch = std::min(MaxBatch, candidates.size());
  for (std::size_t i = 0; i < batch; ++i) {
    const auto candidate = candidates[i];
    if (!maskAt(coarsened, candidate.level, candidate.x, candidate.z))
      continue;
    clearDescendants(coarsened, candidate.level, candidate.x, candidate.z);
    coarsened.masks[nodeKey(candidate.level, candidate.x, candidate.z)] = 0;
    changed = true;
  }
  if (!changed) return false;
  balance(coarsened, rootsPerAxis, enabledLevels);

  bool complete = true;
  for (int z = 0; z < rootsPerAxis && complete; ++z)
    for (int x = 0; x < rootsPerAxis && complete; ++x) {
      const auto root = nodeKey(RootLevel, x, z);
      // Roots absent from the pending horizon are already released by the
      // runtime and may have lost their native surface; they are not a reason
      // to reject safe in-horizon coarsening.
      if (!pending.masks.count(root)) continue;
      if (coarsened.masks.count(root))
        complete = planReady(coarsened, RootLevel, x, z, planReady);
    }
  if (!complete) return false;

  active = std::move(coarsened);
  return true;
}

}  // namespace heightflight::selection
