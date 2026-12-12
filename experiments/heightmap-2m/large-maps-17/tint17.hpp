// Read-only authored colour at every native sample of the dyadic lattice.
#pragma once
namespace study {
extern "C" const unsigned char landscape17[];
asm(".section .rodata\n.balign 64\n.global landscape17\nlandscape17:\n.incbin \"material.bin\"\n.previous");
struct alignas(16) Tint17 {float r,g,b,a;};
struct TintTable17 {
    Tint17 palette[256];
    B root[129*129];
    alignas(64) B detail[256*256];
    B clut[1024];
};
static_assert(sizeof(TintTable17)==4096+16704+65536+1024);
static const TintTable17& atlas17=*reinterpret_cast<const TintTable17*>(landscape17);

struct alignas(64) Slice17 {B index[4225],kind[256];};
static Slice17 pages17[51];
static B staging17[4225];
static const B* native17[Max];
static const B* kinds17[Max];
alignas(64) static Tint17 shade17[Max][81];
alignas(64) static Tint17 paint17[7168*3];
static inline Tint17 middle17(const Tint17& a,const Tint17& b){
    return {(.5f*(a.r+b.r)),(.5f*(a.g+b.g)),(.5f*(a.b+b.b)),128.f};
}
static inline Tint17 fade17(const Tint17& a,const Tint17& b,I phase){
    float w=phase*.0625f;
    return {a.r+(b.r-a.r)*w,a.g+(b.g-a.g)*w,a.b+(b.b-a.b)*w,128.f};
}
static inline void edge17(Tint17*& out,const Tint17& a,const Tint17& b,const Tint17& c,I nx,I nz){
    const Tint17 first=nz==1?c:middle17(a,c);
    *out++=a;
    if(nx==2){
        Tint17 mid=middle17(a,b);
        *out++=mid;*out++=first;*out++=mid;
    }
    *out++=b;*out++=first;
    if(nz==2){*out++=first;*out++=b;*out++=c;}
}
static inline void quad17(Tint17* d,const Tint17* a,const Tint17* b){
    asm volatile(
        "lq $8,0(%1)\n\tlq $9,16(%1)\n\tlq $10,0(%2)\n\tlq $11,16(%2)\n\t"
        "sq $8,0(%0)\n\tsq $9,16(%0)\n\tsq $10,32(%0)\n\t"
        "sq $11,48(%0)\n\tsq $10,64(%0)\n\tsq $9,80(%0)\n\t"
        : : "r"(d),"r"(a),"r"(b) : "$8","$9","$10","$11","memory");
}
static inline void row17(Tint17* d,const Tint17* a,const Tint17* b){
    // Follow the same four anti-diagonals as the position fast path.
    asm volatile(
        "lq $8,0(%1)\n\tlq $9,16(%1)\n\tlq $10,0(%2)\n\tlq $11,16(%2)\n\t"
        "sq $8,0(%0)\n\tsq $9,16(%0)\n\tsq $10,32(%0)\n\tsq $11,48(%0)\n\tsq $10,64(%0)\n\tsq $9,80(%0)\n\t"
        "lq $8,32(%1)\n\tlq $10,32(%2)\n\t"
        "sq $9,96(%0)\n\tsq $8,112(%0)\n\tsq $11,128(%0)\n\tsq $10,144(%0)\n\tsq $11,160(%0)\n\tsq $8,176(%0)\n\t"
        "lq $9,48(%1)\n\tlq $11,48(%2)\n\t"
        "sq $8,192(%0)\n\tsq $9,208(%0)\n\tsq $10,224(%0)\n\tsq $11,240(%0)\n\tsq $10,256(%0)\n\tsq $9,272(%0)\n\t"
        "lq $8,64(%1)\n\tlq $10,64(%2)\n\t"
        "sq $9,288(%0)\n\tsq $8,304(%0)\n\tsq $11,320(%0)\n\tsq $10,336(%0)\n\tsq $11,352(%0)\n\tsq $8,368(%0)\n\t"
        : : "r"(d),"r"(a),"r"(b) : "$8","$9","$10","$11","memory");
}
}
