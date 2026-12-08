// Necessary slot count for a pure split on a balanced, published cut.
// The four final children coexist with the old surface until publication.
inline bool exceedsSplitSlots(unsigned target) {
  const unsigned leaves = store.cut.stats.wholeCut.bags;
  const auto& root = store.slots[0];
  const unsigned pinnedRoot = leaves > 1 && root.state != State::Empty && root.id == 0;
  unsigned minimum = leaves + pinnedRoot + 4;
  // Each side adds at most two finer neighbours or two prerequisite splits.
  if (minimum + 24 <= maxSlots || !store.cut.isPublished(target)) return false;
  if (minimum > maxSlots) return true;

  const auto tile = regular_dvd::tile(target, layout.width);
  unsigned previous[4] = {~0u, ~0u, ~0u, ~0u};
  unsigned coarse[8], count = 0;
  auto requireSplit = [&](unsigned id) {
    for (unsigned i = 0; i < count; ++i) if (coarse[i] == id) return;
    // At most one coarser neighbour and one of its prerequisites per side.
    if (count == 8) return;
    coarse[count++] = id;
    minimum += 3;
  };
  layout.border(tile, [&](int x, int z, unsigned side) {
    const unsigned id = layout.owners[z * layout.width + x];
    auto& last = previous[__builtin_ctz(side)];
    if (id == last) return;
    last = id;
    const int size = regular_dvd::tileSize(id, layout.width);
    if (size < tile.size) {
      // This leaf loses the stitch bit facing the target. Its new mask needs
      // a distinct slot while the old mask is still published.
      ++minimum;
    } else if (size > tile.size) {
      requireSplit(id);
      const unsigned before = layout.prerequisite(id);
      if (before != id) requireSplit(before);
    }
  });
  return minimum > maxSlots;
}
