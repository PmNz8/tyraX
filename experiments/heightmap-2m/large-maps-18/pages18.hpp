// Separate from the terrain quota. Never query coverage from an uncommitted slot.
#pragma once
#include "seed18.hpp"
namespace study {
#if H18_MODE>=20
// Copies into a selected victim only, never from a pending drive read.
template<int N> static inline void copy18(void* dest,const void* source){
    auto* a=static_cast<const B*>(source);
    auto* b=static_cast<B*>(dest);
    if((U(a)|U(b))&15){std::memcpy(b,a,N);return;}
    for(I i=0;i<N/128;i++,a+=128,b+=128){
        asm volatile(
            "lq $8,0(%0)\n\tlq $9,16(%0)\n\tlq $10,32(%0)\n\tlq $11,48(%0)\n\t"
            "lq $12,64(%0)\n\tlq $13,80(%0)\n\tlq $14,96(%0)\n\tlq $15,112(%0)\n\t"
            "sq $8,0(%1)\n\tsq $9,16(%1)\n\tsq $10,32(%1)\n\tsq $11,48(%1)\n\t"
            "sq $12,64(%1)\n\tsq $13,80(%1)\n\tsq $14,96(%1)\n\tsq $15,112(%1)\n\t"
            : : "r"(a),"r"(b) : "$8","$9","$10","$11","$12","$13","$14","$15","memory");
    }
    if constexpr(N%128)std::memcpy(b,a,N%128);
}
#endif
struct alignas(64) Cover18 {
    B extra[512];
    U sites[4096];
    static I size(I l){return l==6?128:512;}
    static bool valid(const B* src,I l,I tail){
        if(l==1||l==3)return true;
        const I start=18424-size(l);
        if(tail>start)return false;
        U check=0x811c9dc5u;
        for(I i=start;i<18424;i+=4)check=(check^Drive::le(src+i))*16777619u;
#if H18_MODE>=20
        if(l){
            src=static_cast<const B*>(__builtin_assume_aligned(src,16));
#pragma GCC unroll 8
            for(I i=18432;i<34816;i+=4)check=(check^Drive::le(src+i))*16777619u;
        }
#else
        if(l)for(I i=18432;i<34816;i+=4)check=(check^Drive::le(src+i))*16777619u;
#endif
        return check==Drive::le(src+18424);
    }
    void install(const B* src,I l){
        if(l==1||l==3)return;
        std::memcpy(extra,src+18424-size(l),size(l));
#if H18_MODE>=20
        if(l)copy18<sizeof(sites)>(sites,src+18432);
#else
        if(l)std::memcpy(sites,src+18432,sizeof(sites));
#endif
#if H18_MODE>=10
        // No extension words for level zero. Its validated header is a
        // conservative height bound over all 65 x 65 full-detail samples.
        else{
            std::memcpy(sites,src,8);
#if H18_MODE>=14 && H18_CACHE
            // Only 128 bytes of ready bits need invalidation. In a level
            // zero slot the rest can store exact, lazily expanded roots.
            std::memset(sites+2,0,32*4);
#endif
        }
#endif
    }
};
static Cover18 covers18[51];
}
