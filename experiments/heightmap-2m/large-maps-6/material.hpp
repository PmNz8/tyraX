#pragma once
namespace study {
struct Material {
    Tyra::StaPipTextureBag chunks[28];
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
        for(I i=0;i<28;i++){
            chunks[i].texture=texture;chunks[i].coordinates=uv+768*i;
            tx::bags[i].texture=chunks+i;
        }
    }
    void map(const Record* pos,I count){
        if(!texture)return;
        for(I i=0;i<count;i++){
            auto& dst=uv[i];
            dst.x=pos[i].x*(1.f/32);dst.y=pos[i].z*(1.f/32);dst.z=1;dst.w=1;
        }
    }
};
}
