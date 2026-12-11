#pragma once
#include <draw.h>
#include <gs_gp.h>
#include <dma.h>
#include <gif_tags.h>
#include "renderer/core/paths/path3/path3_fence.hpp"
namespace study {
// This latch is entered only on a fresh world or an explicit relocation.
// It never re-arms when the camera turns, a slot is evicted or LOD changes.
struct Entry {
    bool pending=false;
    U progress=0;
    void reset(){pending=true;progress=0;}
    void order(Cache& media)const{
#if H11_ENTRY & 2
        if(!pending||media.count<3)return;
        // Leave the contact page first. Group the remaining levels and rows
        // in physical DVD order, starting at the coarse end of the file.
        auto lba=[](U key){return code(level(key),iz(key),ix(key));};
        std::sort(media.want+1,media.want+media.count,[&](Mark a,Mark b){return lba(a.k)>lba(b.k);});
        media.demand.clear();
        for(I i=0;i<media.count;i++){
            media.want[i].q=i+1;
            media.demand.add(i,media.want);
        }
#endif
    }
    bool ready(const Planner& p,const Contact& foot,double x,double z){
        if(!pending)return true;
        U settled=0,local=0;
        for(I j=0;j<p.count;j++){
            U key=p.plan[j].k;
            I side=4<<level(key);
            double dx=std::max(0.,std::abs(side*(ix(key)+.5)-x)-side*.5);
            double dz=std::max(0.,std::abs(side*(iz(key)+.5)-z)-side*.5);
            if(dx*dx+dz*dz>192.*192.)continue;
            ++local;
            settled+=p.updated.get(key,p.active)==p.f.duration;
        }
        progress=std::max(progress,(settled*100)/std::max(1u,local));
        return local&&settled==local&&foot.safe&&p.n*20>=p.count*19;
    }
    void panel()const{
        // Charge the panel to the same frame after the regular 3D fence.
        // One small untextured GS submission. No new FINISH or VRAM allocation.
        alignas(64) static qword_t packet[80];
        auto* z=&tx::view.core.gs.zBuffer;
        dma_channel_wait(DMA_CHANNEL_GIF,0);
        auto* q=packet;
        PACK_GIFTAG(q,GIF_SET_TAG(1,0,0,0,GIF_FLG_PACKED,1),GIF_REG_AD);++q;
        PACK_GIFTAG(q,GS_SET_TEST(0,0,0,0,0,0,1,1),GS_REG_TEST_1);++q;
        auto bar=[&](I x,I y,I w,I h,U rgb){
            U a=(1824+x)*16,b=(1824+y)*16;
            PACK_GIFTAG(q,GIF_SET_TAG(4,0,0,0,GIF_FLG_PACKED,1),GIF_REG_AD);++q;
            PACK_GIFTAG(q,GS_SET_PRIM(6,0,0,0,0,0,0,0,0),GS_REG_PRIM);++q;
            PACK_GIFTAG(q,GS_SET_RGBAQ(rgb>>16,rgb>>8,rgb,128,0x3f800000),GS_REG_RGBAQ);++q;
            PACK_GIFTAG(q,GS_SET_XYZ(a,b,0),GS_REG_XYZ2);++q;
            PACK_GIFTAG(q,GS_SET_XYZ(a+16*w,b+16*h,0),GS_REG_XYZ2);++q;
        };
        bar(-1,-1,450,450,0x0c1a21);
        // H2 monogram and measured near-field readiness.
        constexpr U light=0xe6efe8,accent=0x75dfb5;
        bar(190,186,6,36,light);bar(212,186,6,36,light);bar(196,201,16,6,light);
        bar(228,186,28,6,accent);bar(250,192,6,9,accent);bar(228,201,28,6,accent);
        bar(228,207,6,9,accent);bar(228,216,28,6,accent);
        bar(120,250,208,4,0x284653);
        if(progress)bar(120,250,208*progress/100,4,accent);
        q=draw_enable_tests(q,0,z);
        PACK_GIFTAG(q,GIF_SET_TAG(0,1,0,0,GIF_FLG_PACKED,1),GIF_REG_AD);
        ++q;
        assert(q<=packet+std::size(packet));
        Tyra::path3Fence();
        dma_channel_send_normal(DMA_CHANNEL_GIF,packet,q-packet,0,0);
        dma_channel_wait(DMA_CHANNEL_GIF,0);
    }
};
}
