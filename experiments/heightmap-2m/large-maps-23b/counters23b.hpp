// Diagnostic link only. These calls are left untouched in the DVD executable.
// The input is always a triangle list. No VIF/COP2 synchronization is added.
namespace h23b {
using namespace Tyra;
struct Frame {
    unsigned sync, waits, cull[2], clip[2], near, cullVertices, clipVertices, signature;
};
static Frame f;
template<bool cut> inline void count(const StaPipQBuffer* q) {
    const auto* bag=q->bag;
    unsigned textured=bag->texture && bag->texture->texture;
    unsigned mask=cut?q->clipPlaneMask:0;
    (cut?f.clip:f.cull)[textured]++;
    (cut?f.clipVertices:f.cullVertices)+=q->size;
    f.near+=mask&1;
    unsigned item=q->size | (mask<<10) | (textured<<16) | (unsigned(cut)<<17)
                  | (unsigned(bag->color->single!=nullptr)<<18);
    f.signature=(f.signature*33u)^item;
}
static void layout(){
    auto& q=tx::pipe.core.qbufferRenderer;
    printf("H23B resident=%u clip=%u boards=%u finish=%u buffer=%u\n",
        unsigned(q.getResidentClasses()),unsigned(q.isVU1ClippingEnabled()),
        unsigned(q.areBillboardsResident()),q.path1->getDrawFinishAddr(),unsigned(q.getBufferSize()));
    const StaPipProgramName names[]={StaPipCullColor, StaPipClipColor,
        StaPipCullDirLights, StaPipClipDirLights, StaPipCullTextureDirLights,
        StaPipClipTextureDirLights, StaPipCullTextureColor, StaPipClipTextureColor,
        StaPipCullTextureEnv, StaPipClipTextureEnv, StaPipBillboardColor, StaPipBillboardTexture};
    for(unsigned i=0;i<12;i++){
        auto* p=q.repository.getProgram(names[i]);
        printf("H23B program=%u dest=%u pairs=%u\n",i,p->getDestinationAddress(),p->getProgramSize());
    }
}
}
extern "C" void __real_graph_wait_vsync();
extern "C" void __wrap_graph_wait_vsync(){
    unsigned t=tx::stamp();
    __real_graph_wait_vsync();
    h23b::f.sync+=tx::stamp()-t;
    ++h23b::f.waits;
}
#define H23B_WRAP(name,cut) \
extern "C" void __real_##name(Tyra::StaPipQBufferRenderer*,Tyra::StaPipQBuffer*); \
extern "C" void __wrap_##name(Tyra::StaPipQBufferRenderer* self,Tyra::StaPipQBuffer* q){ \
    h23b::count<cut>(q); \
    __real_##name(self,q); \
}
H23B_WRAP(_ZN4Tyra21StaPipQBufferRenderer4cullEPNS_13StaPipQBufferE,false)
H23B_WRAP(_ZN4Tyra21StaPipQBufferRenderer4clipEPNS_13StaPipQBufferE,true)
#undef H23B_WRAP
