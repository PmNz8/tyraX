    // Each aligned corner is exactly one EE quadword. Sign-extend the
    // positions and lighting scale, zero-extend the original 1/32768 UVs.
    // The stone path additionally evaluates normals and buried supports.
    // Leave vf20..vf31 live through the following sprite projections.
    template<int K> void timber(Batch<K>& b,const Vertex* src,I count,
                                float x,float y,float z,float cx,float scale,float sx,
                                float light,float alpha){
        constexpr float p=1.f/512,st=1.f/32768;
        float gain=light*(1.f/8192);
        alignas(16) const float m[6][4]={
            {cx*p,0,sx*p,0},{0,scale*p,0,0},{-sx*p,0,cx*p,0},
            {x,y,z,1},{gain,gain,gain,alpha},{st,st,1,1}};
        asm volatile(
            "lqc2 $vf1,0(%0)\n\tlqc2 $vf2,16(%0)\n\t"
            "lqc2 $vf3,32(%0)\n\tlqc2 $vf4,48(%0)\n\t"
            "lqc2 $vf5,64(%0)\n\tlqc2 $vf6,80(%0)\n\t"
            : : "r"(m):"memory");
        for(I i=0;i<count;i++){
            int dst=b.used+i;
            asm volatile(
                "lq $8,0(%0)\n\t"
                "pcgth $9,$zero,$8\n\t"
                "pextlh $10,$9,$8\n\t"
                "pextuh $11,$zero,$8\n\t"
                "qmtc2 $10,$vf7\n\t"
                "qmtc2 $11,$vf8\n\t"
                "vitof0.xyzw $vf7,$vf7\n\t"
                "vitof0.xy $vf8,$vf8\n\t"
                "vaddx.w $vf9,$vf5,$vf0\n\t"
                "vaddx.zw $vf8,$vf6,$vf0\n\t"
                "vmulax.xyzw $ACC,$vf1,$vf7\n\t"
                "vmadday.xyzw $ACC,$vf2,$vf7\n\t"
                "vmaddaz.xyzw $ACC,$vf3,$vf7\n\t"
                "vmaddw.xyzw $vf10,$vf4,$vf0\n\t"
                "vmulw.xyz $vf9,$vf5,$vf7\n\t"
                "vmul.xy $vf8,$vf8,$vf6\n\t"
                "sqc2 $vf10,0(%1)\n\t"
                "sqc2 $vf9,0(%2)\n\t"
                "sqc2 $vf8,0(%3)\n\t"
                : : "r"(src+i),"r"(b.pos+dst),"r"(b.tint+dst),"r"(b.uv+dst)
                : "$8","$9","$10","$11","memory");
        }
        b.used+=count;
    }
