    static inline void flat17(Tint17* p,I count){
        const Tint17 neutral={.5f/256.f,.5f/256.f,1,1};
        // A partly textured bag can contain far triangles. Only their
        // coordinates receive the neutral texel. Keep near spans reusable.
        for(;count>=8;count-=8,p+=8){
            asm volatile(
                "lq $8,0(%1)\n\t"
                "sq $8,0(%0)\n\tsq $8,16(%0)\n\tsq $8,32(%0)\n\tsq $8,48(%0)\n\t"
                "sq $8,64(%0)\n\tsq $8,80(%0)\n\tsq $8,96(%0)\n\tsq $8,112(%0)\n\t"
                : : "r"(p),"r"(&neutral) : "$8","memory");
        }
        while(count-->0)*p++=neutral;
    }
    void select17(I count){
        if(!texture)return;
        // Keep the same bounded set of vertex addresses every frame. Tyra
        // caches precise package bounds by address and VU program class.
        I r=0;
        for(I i=0,start=0;start<count;++i,start+=tx::span){
            I end=std::min<I>(start+tx::span,count);
            I cursor=start;
            bool detail=false;
            while(r<segments17&&blocks17[r].start*3<end){
                const I a=blocks17[r].start*3,b=blocks17[r].end*3;
                if(cursor<a)flat17(coords17+cursor,a-cursor);
                detail=true;cursor=b;
                if(b>end)break;
                ++r;
            }
            if(detail&&cursor<end)flat17(coords17+cursor,end-cursor);
            tx::bags[i].texture=detail?chunks+i:nullptr;
        }
    }
