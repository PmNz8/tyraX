// On-disc layout. Little-endian, 2048-byte sectors. Keep the optional
// environment extent immediately after the smaller base page.
#pragma once
#include <cstdint>
namespace h22 {
using Code = std::uint16_t;
constexpr unsigned Version = 0x22010000u;
constexpr int Heights = 16, Colors = 8480, Kinds = 12720;
constexpr int Slopes = Kinds + 256, SlopeBytes = 512;
constexpr unsigned Survey = 0x8000u;
constexpr int Cover = 14328, Sum = 14332, Bytes = 14336;
constexpr int Count = 65 * 65, Sectors = Bytes / 2048;
constexpr float Unit = 2000.f / 65535.f;
inline float metres(Code q) { return float(q) * Unit; }
inline unsigned fold(unsigned hash, unsigned word) { return (hash ^ word) * 16777619u; }
static_assert(Heights + 2 * Count <= Colors && Colors + Count <= Kinds);
static_assert(Slopes + SlopeBytes <= Cover - 512 && Sum + 4 == Bytes);
}
