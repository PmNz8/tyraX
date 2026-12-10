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
static I leading(U x){
#if defined(_EE) && H6_BOUNDS
    // PLZCW skips the sign bit. Insert a zero sign bit first. For x=1
    // it returns 31 on an all-zero word, exactly the required count.
    U n;asm("plzcw %0,%1":"=r"(n):"r"(x>>1));return I(n);
#else
    return __builtin_clz(x);
#endif
}
static float rounded(std::int64_t a,I scale){
    if(!a)return 0;
    std::uint64_t t=a<0?-a:a;
    U high=U(t>>32);
    I top=high?63-leading(high):31-leading(U(t));
    I k=top-23;
    U m;
    if(k<=0)m=U(t)<<(-k);
    else{
        m=U(t>>k);
        std::uint64_t half=std::uint64_t(1)<<(k-1);
        std::uint64_t tail=t&((half<<1)-1);
        m+=(tail>half||(tail==half&&(m&1u)));
    }
    U bits=(U(a<0)<<31)+(U(top+127+scale-1)<<23)+m;
    float x;std::memcpy(&x,&bits,4);return x;
}
static float fromQ(std::int64_t a){return rounded(a,-29);}
// Native EE addition truncates. Match the reference's separate binary32
// roundings at construction, before the exact visibility fallback uses them.
static float addRN(float a,float b){
    U u,v;std::memcpy(&u,&a,4);std::memcpy(&v,&b,4);
    if((u<<1)<(v<<1))std::swap(u,v);
    I e=(u>>23)&255,f=(v>>23)&255;
    if(Stats)assert(e<255&&f<255&&(f||!(v<<1)));
    if(!f||e-f>=26){
        float result;std::memcpy(&result,&u,4);return result;
    }
    std::int64_t hi=std::int64_t((u&0x7fffff)|0x800000)<<(e-f);
    I lo=I((v&0x7fffff)|0x800000);
    hi+=(u^v)>>31?-lo:lo;
    return rounded(u>>31?-hi:hi,f-150);
}
static float boundMid(const float* h,I row,I x,I z){
    const float* p=h+(z/2)*row+x/2;
    if(!(x&1)&&!(z&1))return *p;
    return addRN(p[x&1],p[(z&1)*row])*.5f;
}
