#include "height_flight_vu.hpp"
#include "height_morph.hpp"
#include "math/vec4.hpp"
#include "renderer/models/color.hpp"
#include <cstddef>
#include <cstdint>
#include <array>
#include <cstring>

namespace heightflight {
namespace {
constexpr int Side = 9;
constexpr int Count = Side * Side;
constexpr int Rounded = (Count + 3) & ~3;
struct alignas(16) Quad { float x, y, z, w; };

struct Layout {
  alignas(16) std::array<float, Rounded> weightsX{};
  alignas(16) std::array<float, Rounded> weightsZ{};
  std::array<Quad, Rounded> coords{};
  constexpr Layout() {
    for (int i = 0; i < Count; ++i) {
      const int x = i % Side, z = i / Side;
      weightsX[i] = (x == 0 || x == Side-1) ? 1.f : .5f;
      weightsZ[i] = (z == 0 || z == Side-1) ? 1.f : .5f;
      coords[i] = {float(x), 0.f, float(z), 0.f};
    }
  }
};
constexpr Layout layout;
constexpr Quad sun = {.37f,.45f,.44f,.55f};

// Four consecutive samples occupy x/y/z/w. VU0 has one scalar Q register;
// issue the first reciprocal square root ahead of the independent sun dot.
// Invalid padding in the tail never enters the Q pipeline.
template<bool Tail>
inline __attribute__((always_inline)) void shadeFour(
    const float* left, const float* right, const float* up, const float* down,
    const float* wx, const float* wz, const Quad& scale, float* intensity) {
  asm volatile(
      "lqc2         $vf1, 0(%[left])          \n\t"
      "lqc2         $vf2, 0(%[right])         \n\t"
      "lqc2         $vf3, 0(%[up])            \n\t"
      "lqc2         $vf4, 0(%[down])          \n\t"
      "lqc2         $vf5, 0(%[wx])            \n\t"
      "lqc2         $vf6, 0(%[wz])            \n\t"
      "lqc2         $vf9, 0(%[scale])         \n\t"
      "lqc2         $vf10, 0(%[sun])          \n\t"
      "vsub.xyzw    $vf1, $vf1, $vf2         \n\t"
      "vsub.xyzw    $vf3, $vf3, $vf4         \n\t"
      "vmul.xyzw    $vf1, $vf1, $vf5         \n\t"
      "vmul.xyzw    $vf3, $vf3, $vf6         \n\t"
      "vmul.xyzw    $vf5, $vf1, $vf1         \n\t"
      "vmul.xyzw    $vf6, $vf3, $vf3         \n\t"
      "vaddx.xyzw   $vf5, $vf5, $vf9         \n\t"
      "vadd.xyzw    $vf5, $vf5, $vf6         \n\t"
      "vrsqrt       $Q, $vf0w, $vf5x         \n\t"
      "vmulx.xyzw   $vf7, $vf1, $vf10        \n\t"
      "vmulz.xyzw   $vf8, $vf3, $vf10        \n\t"
      "vaddy.xyzw   $vf7, $vf7, $vf9         \n\t"
      "vadd.xyzw    $vf7, $vf7, $vf8         \n\t"
      "vwaitq                                \n\t"
      "vmulq.x      $vf7, $vf7, $Q           \n\t"
      :
      : [left]"r"(left), [right]"r"(right), [up]"r"(up), [down]"r"(down),
        [wx]"r"(wx), [wz]"r"(wz), [scale]"r"(&scale), [sun]"r"(&sun)
      : "memory");
  if constexpr (!Tail) {
    asm volatile(
      "vrsqrt       $Q, $vf0w, $vf5y         \n\t"
      "vwaitq                                \n\t"
      "vmulq.y      $vf7, $vf7, $Q           \n\t"
      "vrsqrt       $Q, $vf0w, $vf5z         \n\t"
      "vwaitq                                \n\t"
      "vmulq.z      $vf7, $vf7, $Q           \n\t"
      "vrsqrt       $Q, $vf0w, $vf5w         \n\t"
      "vwaitq                                \n\t"
      "vmulq.w      $vf7, $vf7, $Q           \n\t"
      : : : "memory");
  }
  asm volatile(
      "vmaxx.xyzw   $vf7, $vf7, $vf0         \n\t"
      "vminiw.xyzw  $vf7, $vf7, $vf0         \n\t"
      "vmuly.xyzw   $vf7, $vf7, $vf10        \n\t"
      "vaddw.xyzw   $vf7, $vf7, $vf10        \n\t"
      "vmulz.xyzw   $vf7, $vf7, $vf9         \n\t"
      "sqc2         $vf7, 0(%[out])          \n\t"
      : : [out]"r"(intensity) : "memory");
}

template<bool Tail>
inline __attribute__((always_inline)) void positionsFour(
    const float* h, const Quad* coords, const Quad& origin, const Quad& step,
    Tyra::Vec4* out) {
  asm volatile(
      "lqc2         $vf9,  0(%[origin])      \n\t"
      "lqc2         $vf10, 0(%[step])        \n\t"
      "lqc2         $vf5,  0(%[h])           \n\t"
      "lqc2         $vf1,  0(%[coords])      \n\t"
      "vmulx.xz     $vf1, $vf1, $vf10        \n\t"
      "vadd.xyzw    $vf1, $vf1, $vf9         \n\t"
      "vaddx.y      $vf1, $vf0, $vf5         \n\t"
      "sqc2         $vf1, 0(%[out])          \n\t"
      : : [origin]"r"(&origin), [step]"r"(&step), [h]"r"(h),
          [coords]"r"(coords), [out]"r"(out) : "memory");
  if constexpr (!Tail) {
    asm volatile(
      "lqc2         $vf2, 16(%[coords])      \n\t"
      "lqc2         $vf3, 32(%[coords])      \n\t"
      "lqc2         $vf4, 48(%[coords])      \n\t"
      "vmulx.xz     $vf2, $vf2, $vf10        \n\t"
      "vmulx.xz     $vf3, $vf3, $vf10        \n\t"
      "vmulx.xz     $vf4, $vf4, $vf10        \n\t"
      "vadd.xyzw    $vf2, $vf2, $vf9         \n\t"
      "vadd.xyzw    $vf3, $vf3, $vf9         \n\t"
      "vadd.xyzw    $vf4, $vf4, $vf9         \n\t"
      "vaddy.y      $vf2, $vf0, $vf5         \n\t"
      "vaddz.y      $vf3, $vf0, $vf5         \n\t"
      "vaddw.y      $vf4, $vf0, $vf5         \n\t"
      "sqc2         $vf2, 16(%[out])         \n\t"
      "sqc2         $vf3, 32(%[out])         \n\t"
      "sqc2         $vf4, 48(%[out])         \n\t"
      : : [coords]"r"(coords), [out]"r"(out) : "memory");
  }
}
}  // namespace

void positionsVu(const float* heights, float originX, float originZ,
                 float spacing, Tyra::Vec4* positions) {
  static_assert(sizeof(Tyra::Vec4) == 16 && alignof(Tyra::Vec4) >= 16);
  const Quad origin{originX, 0.f, originZ, 1.f}, step{spacing,0,0,0};
  alignas(16) float samples[Rounded];
  std::memcpy(samples, heights, Count * sizeof(float));
  samples[81] = samples[82] = samples[83] = 0;
  for (int i = 0; i < Count-1; i += 4)
    positionsFour<false>(samples+i, layout.coords.data()+i, origin, step, positions+i);
  positionsFour<true>(samples+80, layout.coords.data()+80, origin, step, positions+80);
}

void shadeVu(const float* heights, float spacing, float* intensity) {
  alignas(16) float left[Rounded], right[Rounded], up[Rounded], down[Rounded], out[Rounded];
  constexpr int RowBytes = Side * sizeof(float);
  // Prepare contiguous neighbour streams. The EE staging and final copy are
  // intentionally part of the measured VU arm. User buffers may be unaligned.
  std::memcpy(up, heights, RowBytes);
  std::memcpy(up+Side, heights, (Count-Side)*sizeof(float));
  std::memcpy(down, heights+Side, (Count-Side)*sizeof(float));
  std::memcpy(down+Count-Side, heights+Count-Side, RowBytes);
  for (int row = 0; row < Count; row += Side) {
    left[row] = heights[row];
    std::memcpy(left+row+1, heights+row, RowBytes-sizeof(float));
    std::memcpy(right+row, heights+row+1, RowBytes-sizeof(float));
    right[row+Side-1] = heights[row+Side-1];
  }
  for (int i = Count; i < Rounded; ++i) left[i]=right[i]=up[i]=down[i]=0;
  const Quad scale{spacing*spacing, .82f*spacing, 220.f, 0.f};
  for (int i = 0; i < Count-1; i += 4)
    shadeFour<false>(left+i,right+i,up+i,down+i,layout.weightsX.data()+i,
                     layout.weightsZ.data()+i,scale,out+i);
  shadeFour<true>(left+80,right+80,up+80,down+80,layout.weightsX.data()+80,
                  layout.weightsZ.data()+80,scale,out+80);
  std::memcpy(intensity, out, Count*sizeof(float));
}

void packStripVu(const SurfaceGrid& grid, const std::uint16_t* byteOffsets,
                 int count, Tyra::Vec4* xyz, Tyra::Color* colors) {
  static_assert(sizeof(Tyra::Vec4)==16 && alignof(Tyra::Vec4)>=16,
                "sqc2 and DMA require aligned Vec4 streams");
  static_assert(sizeof(Tyra::Color)==16 && alignof(Tyra::Color)>=16,
                "sqc2 and DMA require aligned Color streams");
  static_assert(offsetof(SurfaceVertex,height)==12);
  // buildStrips() pads every strip to a triple. Keep this guard here so a
  // future caller cannot enter the grouped assembly with a scalar tail.
  if (count <= 0 || count % 3 != 0) return;

  // The alpha lanes are initialized once. Each iteration copies only xyz
  // from the source colour and the height into the destination y lane.
  struct alignas(16) Quad { float x,y,z,w; };
  static constexpr Quad alpha={0.f,0.f,0.f,128.f};
  const char* base=reinterpret_cast<const char*>(grid.data());
  std::uintptr_t t0,t1,t2;
  float h0,h1,h2;
  int groups=count/3;
  asm volatile(
      ".set push\n\t.set noreorder\n\t"
      "lqc2 $vf4, 0(%[alpha])\n\t"
      "lqc2 $vf5, 0(%[alpha])\n\t"
      "lqc2 $vf6, 0(%[alpha])\n\t"
      "1:\n\t"
      "lhu %[t0], 0(%[off])\n\t"
      "lhu %[t1], 2(%[off])\n\t"
      "lhu %[t2], 4(%[off])\n\t"
      "addu %[t0], %[t0], %[base]\n\t"
      "addu %[t1], %[t1], %[base]\n\t"
      "addu %[t2], %[t2], %[base]\n\t"
      "lqc2 $vf1, 0(%[t0])\n\t"
      "lqc2 $vf2, 0(%[t1])\n\t"
      "lqc2 $vf3, 0(%[t2])\n\t"
      "lwc1 %[h0], 12(%[t0])\n\t"
      "lwc1 %[h1], 12(%[t1])\n\t"
      "lwc1 %[h2], 12(%[t2])\n\t"
      "vmove.xyz $vf4, $vf1\n\t"
      "vmove.xyz $vf5, $vf2\n\t"
      "vmove.xyz $vf6, $vf3\n\t"
      "sqc2 $vf4, 0(%[col])\n\t"
      "sqc2 $vf5, 16(%[col])\n\t"
      "sqc2 $vf6, 32(%[col])\n\t"
      "swc1 %[h0], 4(%[xyz])\n\t"
      "swc1 %[h1], 20(%[xyz])\n\t"
      "swc1 %[h2], 36(%[xyz])\n\t"
      "addiu %[off], %[off], 6\n\t"
      "addiu %[col], %[col], 48\n\t"
      "addiu %[groups], %[groups], -1\n\t"
      "bnez %[groups], 1b\n\t"
      "addiu %[xyz], %[xyz], 48\n\t"
      ".set pop\n\t"
      : [t0]"=&r"(t0),[t1]"=&r"(t1),[t2]"=&r"(t2),
        [h0]"=&f"(h0),[h1]"=&f"(h1),[h2]"=&f"(h2),
        [off]"+&r"(byteOffsets),[col]"+&r"(colors),
        [xyz]"+&r"(xyz),[groups]"+&r"(groups)
      : [base]"r"(base),[alpha]"r"(&alpha) : "memory");
}
namespace {
struct Pair { std::uint16_t first, second; };
constexpr auto parentPairs() {
  std::array<Pair,81> pairs{};
  for (int z=0;z<9;++z) for (int x=0;x<9;++x) {
    const int base=9*(z/2)+x/2;
    const int a=base+((x&1)&&(z&1));
    const int b=base+((z&1)?9:(x&1));
    pairs[9*z+x]={static_cast<std::uint16_t>(16*a),static_cast<std::uint16_t>(16*b)};
  }
  return pairs;
}
constexpr auto Pairs=parentPairs();
static_assert(sizeof(SurfaceVertex)==16 && sizeof(Pair)==4);

void morphRowVu(const SurfaceVertex* parent,const Pair* pair,const SurfaceVertex* fine,
                SurfaceVertex* out,const Quad& ramp) {
  std::uintptr_t a,b;
  int count=9;
  asm volatile(
      ".set push\n\t.set noreorder\n\t"
      "lqc2 $vf4, 0(%[ramp])\n\t"
      "1:\n\t"
      "lhu %[a], 0(%[pairs])\n\t"
      "lhu %[b], 2(%[pairs])\n\t"
      "addu %[a], %[base], %[a]\n\t"
      "addu %[b], %[base], %[b]\n\t"
      "lqc2 $vf1, 0(%[a])\n\t"
      "lqc2 $vf2, 0(%[b])\n\t"
      "lqc2 $vf3, 0(%[fine])\n\t"
      "vadd.xyzw $vf1, $vf1, $vf2\n\t"
      "vmulz.xyzw $vf1, $vf1, $vf4\n\t"
      "vsub.xyzw $vf3, $vf3, $vf1\n\t"
      "vmulx.xyzw $vf3, $vf3, $vf4\n\t"
      "vadd.xyzw $vf3, $vf3, $vf1\n\t"
      "vaddy.x $vf4, $vf4, $vf4\n\t"
      "sqc2 $vf3, 0(%[out])\n\t"
      "addiu %[pairs], %[pairs], 4\n\t"
      "addiu %[fine], %[fine], 16\n\t"
      "addiu %[count], %[count], -1\n\t"
      "bnez %[count], 1b\n\t"
      "addiu %[out], %[out], 16\n\t"
      ".set pop\n\t"
      : [a]"=&r"(a),[b]"=&r"(b),[pairs]"+&r"(pair),[fine]"+&r"(fine),
        [out]"+&r"(out),[count]"+&r"(count)
      : [base]"r"(parent),[ramp]"r"(&ramp) : "memory");
}
}

void morphGrid(const SurfaceGrid& parent,int quadrant,const SurfaceGrid& detail,
               const CornerWeights& weights,SurfaceGrid& out) {
  const auto* base=parent.data()+4*(quadrant&1)+36*(quadrant>>1);
  for (int z=0;z<9;++z) {
    const int left=(8-z)*weights[0]+z*weights[2];
    const int right=(8-z)*weights[1]+z*weights[3];
    const Quad ramp{left*(1.f/(8*FullDetail)),(right-left)*(1.f/(64*FullDetail)),.5f,0.f};
    const int offset=9*z;
    morphRowVu(base,Pairs.data()+offset,detail.data()+offset,out.data()+offset,ramp);
  }
}
}  // namespace heightflight
