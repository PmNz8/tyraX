// Separate from the terrain quota. Never query coverage from an uncommitted slot.
#pragma once
#include "seed18.hpp"
namespace study {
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
        if(l)for(I i=18432;i<34816;i+=4)check=(check^Drive::le(src+i))*16777619u;
        return check==Drive::le(src+18424);
    }
    void install(const B* src,I l){
        if(l==1||l==3)return;
        std::memcpy(extra,src+18424-size(l),size(l));
        if(l)std::memcpy(sites,src+18432,sizeof(sites));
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
