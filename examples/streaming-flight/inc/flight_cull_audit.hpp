#pragma once
#include <cstdint>
#include <cstring>

namespace heightflight::cullaudit {
inline constexpr unsigned Words = 14;
enum Field { Frame, Walk, Tested, Outside, Inside, Intersect, Masks, Corners,
             DrawKeys, SourceRevisions, Weights, Surface, Detail, Vertices };
inline std::uint32_t fields[Words]{};
inline bool enabled=false;

inline void begin(bool record, unsigned routeFrame) {
  enabled=record;
  if (!enabled) return;
  std::memset(fields, 0, sizeof(fields));
  fields[Detail]=routeFrame%240==0;
}

inline std::uint32_t mix(std::uint32_t h, std::uint32_t v) {
  return (h^v)*16777619u;
}

inline std::uint32_t key(std::uint64_t id) {
  return mix(mix(2166136261u, static_cast<std::uint32_t>(id >> 32)),
             static_cast<std::uint32_t>(id));
}
inline std::uint32_t finish(std::uint32_t v) {
  v^=v>>16;
  v*=0x85ebca6bu;
  v^=v>>13;
  v*=0xc2b2ae35u;
  return v^(v>>16);
}

template<class Plan>
inline void plan(const Plan& active) {
  if (!enabled || !fields[Detail]) return;
  for (const auto& entry : active.masks)
    fields[Masks]+=finish(mix(key(entry.first),entry.second));
  for (const auto& entry : active.coarseCorners)
    fields[Corners]+=finish(mix(key(entry.first),entry.second));
}

template<class Geometry>
inline void submit(const Geometry& tile, unsigned mask) {
  if (!enabled) return;
  const auto id=mix(key(tile.key),mask);
  fields[DrawKeys]+=finish(id);
  fields[SourceRevisions]+=finish(mix(id,tile.dataRevision));
  auto weights=id;
  for (const auto w : tile.weights) weights=mix(weights,w);
  fields[Weights]+=finish(weights);
  if (!fields[Detail]) return;
  auto surface=id;
  for (const auto& vertex : tile.surface()) {
    std::uint32_t bits[4];
    static_assert(sizeof(vertex)==sizeof(bits));
    std::memcpy(bits,&vertex,sizeof(bits));
    for (auto component : bits) surface=mix(surface,component);
  }
  fields[Surface]+=finish(surface);
  fields[Vertices]+=tile.surface().size();
}
}
