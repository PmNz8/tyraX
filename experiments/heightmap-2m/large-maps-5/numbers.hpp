// Every finite input multiplied by 2^24 is truncated toward zero exactly as
// in C1. The source contract and seven-level residual bound keep shifts safe.
static std::int64_t toQ(float x){
    U u;std::memcpy(&u,&x,4);
    I k=I((u>>23)&255)-126;
    if(k<=-24)return 0;
    if constexpr(Stats)assert(k<20);
    U m=(u&0x7fffff)|0x800000;
    std::int64_t a=k<0?m>>(-k):std::int64_t(m)<<k;
    return u>>31?-a:a;
}
// Round the signed numerator once, ties to even, scaling by 2^-29 via the
// binary32 exponent. No conversion through single-precision intermediates.
static float fromQ(std::int64_t a){
    if(!a)return 0;
    std::uint64_t t=a<0?-a:a;
    U high=U(t>>32);
    I top=high?63-__builtin_clz(high):31-__builtin_clz(U(t));
    I k=top-23;
    U m;
    if(k<=0)m=U(t)<<(-k);
    else{
        m=U(t>>k);
        std::uint64_t half=std::uint64_t(1)<<(k-1);
        std::uint64_t tail=t&((half<<1)-1);
        m+=(tail>half||(tail==half&&(m&1u)));
    }
    U bits=(U(a<0)<<31)+(U(top+127-29-1)<<23)+m;
    float x;std::memcpy(&x,&bits,4);return x;
}
