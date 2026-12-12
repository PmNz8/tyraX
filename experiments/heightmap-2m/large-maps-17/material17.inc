        Tyra::TextureBuilderData src;
        src.width=src.height=256;src.name="Fell17";
        src.data=const_cast<B*>(atlas17.detail);
        src.bpp=Tyra::bpp8;
        src.clutWidth=src.clutHeight=16;
        src.clut=const_cast<B*>(atlas17.clut);
        texture=new Tyra::Texture(&src);
        tx::constant=Tyra::Color(128,128,128,128);
        tx::info.shadingType=Tyra::TyraShadingGouraud;
        for(I i=0;i<tx::bagCount;i++){
            chunks[i].texture=texture;chunks[i].coordinates=uv+tx::span*i;
            tx::bags[i].texture=H17_NEAR==0?nullptr:chunks+i;
            palette17[i].single=nullptr;
            palette17[i].many=reinterpret_cast<Tyra::Color*>(paint17)+tx::span*i;
            tx::bags[i].color=palette17+i;
        }
#if H17_HAZE
        core.setFog(Tyra::Color(167,191,206,128),230.f,8240.f);
#endif
