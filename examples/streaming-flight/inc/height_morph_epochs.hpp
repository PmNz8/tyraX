#pragma once

#include <cstddef>
#include <cstdint>
#include <unordered_map>

namespace heightflight {

// Shared lattice-corner epochs for temporal morphing. Touching an existing
// key never changes its start epoch; it only keeps the key alive while a
// visible neighbour continues to use it.
class MorphEpochTable {
  struct Entry {
    std::uint32_t start = 0;
    std::uint32_t lastTouch = 0;
  };

  std::unordered_map<std::uint64_t, Entry> entries;
  std::size_t limit = 1024;

 public:
  explicit MorphEpochTable(const std::size_t capacity = 1024) : limit(capacity) {
    entries.reserve(capacity);
  }

  std::uint32_t touch(const std::uint64_t key, const std::uint32_t frame) {
    auto found = entries.find(key);
    if (found == entries.end()) {
      found = entries.emplace(key, Entry{frame, frame}).first;
    } else {
      found->second.lastTouch = frame;
    }
    return found->second.start;
  }

  // Run once per frame after visible tiles have touched their corners. The
  // visible set is therefore never collected merely because it stayed on
  // screen longer than the old per-entry touch window.
  void collect(const std::uint32_t frame, const std::uint32_t maxAge = 64) {
    if (entries.size() <= limit) return;
    for (auto cursor = entries.begin(); cursor != entries.end();) {
      if (frame - cursor->second.lastTouch > maxAge)
        cursor = entries.erase(cursor);
      else
        ++cursor;
    }
  }

  std::size_t size() const { return entries.size(); }
};

}  // namespace heightflight
