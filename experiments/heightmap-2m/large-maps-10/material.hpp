#pragma once
namespace study {
struct Material {
    Tyra::StaPipTextureBag chunks[tx::bagCount];
    Tyra::Texture* texture=nullptr;
    alignas(64) U head[16];
    alignas(64) Tyra::Vec4 uv[7168*3];
    U tail[16];
    void init(bool on){
        // The 448-square render target retains the settings constructor's
        // default 512/448 aspect. Match the square 60-degree coverage contract.
        auto& core=tx::view.core;
        printf("H6 raster aspect before=%.6f width=%d height=%d\n",core.settings.getAspectRatio(),
            I(core.settings.getWidth()),I(core.settings.getRenderHeightF()));
        core.settings.aspectRatio=1.f;
        core.renderer3D.frustumPlanes.lastFov=-1.f;
        core.renderer3D.setFov(60.f);
        tx::view.core.setClearScreenColor(Tyra::Color(132,182,218,128));
        for(U i=0;i<16;i++)head[i]=tail[i]=0x57cde4a9;
        if(!on)return;
        Tyra::TextureBuilderData src;
        src.width=src.height=64;src.name="Fell";
        src.data=new unsigned char[64*64*4];
        U seed=37;
        auto noise=[&](){seed=1664525u*seed+1013904223u;return int(seed>>27)-16;};
        // Seamless earth, grass and lichen patches in one repeating RGBA tile.
        for(int z=0;z<64;z++)for(int x=0;x<64;x++){
            double a=x*.098174770424681,b=z*.098174770424681;
            double mask=std::sin(3*a+std::cos(2*b))+std::cos(a-2*b)+.4*std::sin(5*b-4*a);
            I q=noise()+I(9*mask)+I(9*std::cos(8*a+7*b+std::sin(a-b)));
            bool gravel=mask+.03*noise()>.85;
            auto p=src.data+4*(z*64+x);
            p[0]=(gravel?137:89)+q;p[1]=(gravel?118:119)+q;p[2]=(gravel?84:60)+q;p[3]=128;
        }
        texture=new Tyra::Texture(&src);
        tx::constant=Tyra::Color(128,128,128,128);
        for(I i=0;i<tx::bagCount;i++){
            chunks[i].texture=texture;chunks[i].coordinates=uv+tx::span*i;
            tx::bags[i].texture=chunks+i;
        }
    }
    void map(const Record* pos,I count){
        if(!texture)return;
        I i=0;
#if H7_VARIANT & 2048
        // Four independent positions in VU0 macro mode. Copy Z into Y,
        // scale XY exactly by 2^-5, then insert Q=1. Incoming W stays 1.
        const U scale=0x3d000000u;
#if H10_FLAGS & 16
        // One scale load per map. Keep independent registers in flight while
        // older results reach the macro-mode store, including Q=1 and W=1.
        asm volatile("qmtc2 %0,$vf1"::"r"(scale):"memory");
        for(;i+8<=count;i+=8){
#define UV8(OP) OP(4,0) OP(5,16) OP(6,32) OP(7,48) OP(8,64) OP(9,80) OP(10,96) OP(11,112)
#define READV(V,O) "lqc2 $vf" #V "," #O "(%0)\n\t"
#define MOVEZ(V,O) "vaddz.y $vf" #V ",$vf0,$vf" #V "\n\t"
#define SCALE(V,O) "vmulx.xy $vf" #V ",$vf" #V ",$vf1\n\t"
#define SETQ(V,O) "vaddw.z $vf" #V ",$vf0,$vf0\n\t"
#define STORE(V,O) "sqc2 $vf" #V "," #O "(%1)\n\t"
            asm volatile(UV8(READV) UV8(MOVEZ) UV8(SCALE) UV8(SETQ) UV8(STORE)
                : : "r"(pos+i),"r"(uv+i) : "memory");
#undef UV8
#undef READV
#undef MOVEZ
#undef SCALE
#undef SETQ
#undef STORE
        }
#else
        for(;i+4<=count;i+=4){
            asm volatile(
                "qmtc2 %2,$vf1\n\t"
                "lqc2 $vf4,0(%0)\n\t" "lqc2 $vf5,16(%0)\n\t"
                "lqc2 $vf6,32(%0)\n\t" "lqc2 $vf7,48(%0)\n\t"
                "vaddz.y $vf4,$vf0,$vf4\n\t" "vaddz.y $vf5,$vf0,$vf5\n\t"
                "vaddz.y $vf6,$vf0,$vf6\n\t" "vaddz.y $vf7,$vf0,$vf7\n\t"
                "vmulx.xy $vf4,$vf4,$vf1\n\t" "vmulx.xy $vf5,$vf5,$vf1\n\t"
                "vmulx.xy $vf6,$vf6,$vf1\n\t" "vmulx.xy $vf7,$vf7,$vf1\n\t"
                "vaddw.z $vf4,$vf0,$vf0\n\t" "vaddw.z $vf5,$vf0,$vf0\n\t"
                "vaddw.z $vf6,$vf0,$vf0\n\t" "vaddw.z $vf7,$vf0,$vf0\n\t"
                "sqc2 $vf4,0(%1)\n\t" "sqc2 $vf5,16(%1)\n\t"
                "sqc2 $vf6,32(%1)\n\t" "sqc2 $vf7,48(%1)\n\t"
                : : "r"(pos+i),"r"(uv+i),"r"(scale) : "memory");
        }
#endif
#endif
        for(;i<count;i++){
            auto& dst=uv[i];
            dst.x=pos[i].x*(1.f/32);dst.y=pos[i].z*(1.f/32);dst.z=1;dst.w=1;
        }
    }
};
}
