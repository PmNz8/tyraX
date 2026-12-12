// Optional post-cut transfer screen. Each candidate is either a redraw or an
// upward move. The roots cover at most 9 x 9 tiles, plus four per refinement.
struct Later17 { U key,shape; std::int16_t slot; std::uint16_t dest; };
static constexpr I limit17=81+4*Max;
static Later17 later17[limit17];
static I low17,high17,priorEnd17;
static bool plan17;

static inline void reverse17(void* data,I from,I to,I n){
    auto* a=static_cast<B*>(data)+16*(from+n);
    auto* b=static_cast<B*>(data)+16*(to+n);
    // Load the complete overlapping group before the first store.
    for(;n>=8;n-=8,a-=128,b-=128){
        asm volatile(
            "lq $8,-16(%0)\n\tlq $9,-32(%0)\n\tlq $10,-48(%0)\n\tlq $11,-64(%0)\n\t"
            "lq $12,-80(%0)\n\tlq $13,-96(%0)\n\tlq $14,-112(%0)\n\tlq $15,-128(%0)\n\t"
            "sq $8,-16(%1)\n\tsq $9,-32(%1)\n\tsq $10,-48(%1)\n\tsq $11,-64(%1)\n\t"
            "sq $12,-80(%1)\n\tsq $13,-96(%1)\n\tsq $14,-112(%1)\n\tsq $15,-128(%1)\n\t"
            : : "r"(a),"r"(b) : "$8","$9","$10","$11","$12","$13","$14","$15","memory");
    }
    for(;n;--n,a-=16,b-=16)
        asm volatile("lq $8,-16(%0)\n\tsq $8,-16(%1)\n\t": : "r"(a),"r"(b) : "$8","memory");
}

static inline I spanSize17(U cells,I w,I east,I north,I south){
    static constexpr auto table=[](){
        std::array<B,256> result{};
        for(I i=0;i<256;++i)result[i]=__builtin_popcount(i);
        return result;
    }();
    I n=2*(table[cells&255]+table[cells>>8]);
    if((w|east|north|south)==1)return n;
    if(w==2)n+=table[cells&17]+table[(cells>>8)&17];
    if(east==2)n+=table[cells&136]+table[(cells>>8)&136];
    if(north==2)n+=table[cells&15];
    if(south==2)n+=table[cells>>12];
    return n;
}
