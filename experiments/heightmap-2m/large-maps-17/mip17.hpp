// Per-terrain TEX1 override for the pinned, unmodified Tyra library.
// The inherited EE build has -fno-access-control. Keep the exact ABI and
// restore the pipeline LOD state before any settlement or character draw.
#pragma once
#include <dma.h>
#include <gs_gp.h>
#include <gif_tags.h>
#include <draw_sampling.h>
namespace study {
static Tyra::Texture* lodTexture17=nullptr;
static bool mipReady17=false;
static U mipSends17=0;

#define MIP17_FN(PREFIX) PREFIX##_ZN4Tyra21StaPipQBufferRenderer14sendObjectDataEPNS_9StaPipBagEPNS_4M4x4EPNS_26RendererCoreTextureBuffersE
#define MIP17_ARGS Tyra::StaPipQBufferRenderer* self,Tyra::StaPipBag* bag,Tyra::M4x4* mvp,Tyra::RendererCoreTextureBuffers* buffers
extern "C" void MIP17_FN(__real_)(MIP17_ARGS);
extern "C" void MIP17_FN(__wrap_)(MIP17_ARGS){
    if(mipReady17&&bag->texture&&bag->texture->texture==lodTexture17){
        auto* p=self->lod;
        const auto saved=*p;
        p->calculation=LOD_FORMULAIC;
        p->max_level=3;
        p->min_filter=LOD_MIN_LINE_MIPMAP_LINE;
        p->l=0;
        p->k=-(H17_MIP/16.f);
        MIP17_FN(__real_)(self,bag,mvp,buffers);
        *p=saved;
        ++mipSends17;
    }else MIP17_FN(__real_)(self,bag,mvp,buffers);
}
#undef MIP17_FN
#undef MIP17_ARGS

static void bindMips17(Tyra::Texture* texture,Tyra::Texture* levels){
    auto& mgr=tx::view.core.texture;
    const auto entry=mgr.useTexture(levels);
    U base=entry.core->address>>6;
    assert(!(entry.core->address&63));
    // 128 PSMT8 pixels per line, 64 rows per 8192-byte GS page.
    // Addresses are 256-byte blocks, texture width is in 64-pixel units.
    alignas(64) static qword_t packet[2];
    packet[0].dw[0]=GIF_SET_TAG(1,1,0,0,GIF_FLG_PACKED,1);
    packet[0].dw[1]=GIF_REG_AD;
    packet[1].dw[0]=GS_SET_MIPTBP1(base,2,base+64,2,base+96,2);
    packet[1].dw[1]=GS_REG_MIPTBP1_1;
    dma_channel_wait(DMA_CHANNEL_GIF,0);
    dma_channel_send_normal(DMA_CHANNEL_GIF,packet,2,0,0);
    dma_channel_wait(DMA_CHANNEL_GIF,0);
    lodTexture17=texture;mipReady17=true;
}
}
