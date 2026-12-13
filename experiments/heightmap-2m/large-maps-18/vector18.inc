    // VU0 macro mode only between the final scene submission and the
    // extra GIF packet. No library vector calls may borrow vf20..vf31 in
    // this interval. The fixed vec4 copies use vf4..vf9 instead.
    void vectorSetup(const Surface::Clip& c){
        alignas(16) const float source[12][4]={
            {c.x,c.y,c.z,0}, {rx,ux,0,wx}, {0,uy,0,wy}, {rz,uz,0,wz},
            {width,uy,width,uy}, {0,-wy,0,-wy},
            {1,0,1,0}, {0,1,0,1}, {32768,32768,32768,32768},
            {depth,0,0,0},{0,-255.f/8010.f,0,0},{offset,8240.f*255.f/8010.f,0,0}};
        asm volatile(
            "lqc2 $vf20,   0(%0)\n\tlqc2 $vf21,  16(%0)\n\t"
            "lqc2 $vf22,  32(%0)\n\tlqc2 $vf23,  48(%0)\n\t"
            "lqc2 $vf24,  64(%0)\n\tlqc2 $vf25,  80(%0)\n\t"
            "lqc2 $vf26,  96(%0)\n\tlqc2 $vf27, 112(%0)\n\t"
            "lqc2 $vf28, 128(%0)\n\tlqc2 $vf29, 144(%0)\n\t"
            "lqc2 $vf30, 160(%0)\n\tlqc2 $vf31, 176(%0)\n\t"
            ::"r"(source):"memory");
    }
    inline bool project(const Plant18& q,float dx,float dy,float dz,float alpha,Report& r
#if H18_MODE>=16
                        ,U wood=0
#endif
    ){
        static_assert(offsetof(Plant18,icon)==32&&alignof(Plant18)==16);
        const auto& g=q.icon;
        alignas(16) struct {I x,y,r,b,depth,fog,pad;float w;} result;
        asm volatile(
            "lqc2 $vf10, 0(%1) \n\t"
            "lqc2 $vf11, 32(%1) \n\t"
            "vsub.xyz $vf10,$vf10,$vf20 \n\t"
            "vmulax.xyzw $ACC,$vf21,$vf10 \n\t"
            "vmadday.xyzw $ACC,$vf22,$vf10 \n\t"
            "vmaddz.xyzw $vf12,$vf23,$vf10 \n\t"
            "vmaxw.w $vf12,$vf12,$vf0 \n\t"
            "vdiv $Q,$vf0w,$vf12w \n\t"
            "vmulw.y $vf13,$vf30,$vf12 \n\t"
            "vadd.y $vf13,$vf13,$vf31 \n\t"
            "vaddx.w $vf13,$vf12,$vf0 \n\t"
            "vwaitq \n\t"
            "vmulq.xy $vf12,$vf12,$Q \n\t"
            "vmulq.x $vf13,$vf29,$Q \n\t"
            "vmulq.xyzw $vf11,$vf11,$Q \n\t"
            "vadd.x $vf13,$vf13,$vf31 \n\t"
            "vmuly.xyzw $vf14,$vf25,$vf12 \n\t"
            "vmulax.xyzw $ACC,$vf26,$vf12 \n\t"
            "vmaddy.xyzw $vf15,$vf27,$vf12 \n\t"
            "vadd.xyzw $vf14,$vf14,$vf24 \n\t"
            "vftoi0.xy $vf13,$vf13 \n\t"
            "vadd.xyzw $vf15,$vf15,$vf28 \n\t"
            "vmula.xyzw $ACC,$vf14,$vf11 \n\t"
            "vmaddw.xyzw $vf15,$vf15,$vf0 \n\t"
            "sqc2 $vf13, 16(%0) \n\t"
            "vftoi0.xyzw $vf15,$vf15 \n\t"
            "sqc2 $vf15, 0(%0) \n\t"
            ::"r"(&result),"r"(&q):"memory");
        I a=result.x,b=result.y,c=result.r,d=result.b;
#if H18_MODE>=18
        // Every coordinate must be representable by XYZF2. On this 16-bit
        // domain the upper bit of a difference detects each failed test.
        U outside=(36360u-a)|(36360u-b)|(U(c)-29176)|(U(d)-29176)|(U(d)-b-1);
        if(((outside>>31)|(U(a|b|c|d)>>16))||result.w<=1.5f)return false;
#else
        if(c<29176||a>36360||d<29176||b>36360||result.w<=1.5f||d<=b)return false;
        if(U(a|b|c|d)>65535)return false;
#endif
        if(count>=MaxSprites){++r.overflow;return false;}
        U zf=result.depth|(U(std::min(I(255),result.fog))<<24);
        auto* p=request(result.w);
        p[0].sw[0]=g.rgb|(U(alpha*128.f)<<24);p[0].sw[1]=0x3f800000;
        p[0].dw[1]=g.uv0;
        p[1].sw[0]=U(a)|(U(b)<<16);p[1].sw[1]=zf;p[1].dw[1]=g.uv1;
        p[2].sw[0]=U(c)|(U(d)<<16);p[2].sw[1]=zf;p[2].dw[1]=0;
#if H18_MODE>=16
        if(wood)softUV(q,wood,p);
#endif
#if H18_PROFILE
        timing.area+=std::max(0,std::min(c,36352)-std::max(a,29184))*
                     std::max(0,std::min(d,36352)-std::max(b,29184))/256;
#endif
        r.cardV+=2;
        return true;
    }
