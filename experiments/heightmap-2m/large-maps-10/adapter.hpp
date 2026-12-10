#pragma once
#include <tyra>
#include <sifrpc.h>
#include <kernel.h>
#include <timer.h>
#include <cstdio>
#include <cmath>
#include <cassert>
#include <unistd.h>
#include "renderer/core/paths/path1/vif1_queue.hpp"
namespace tx {
using namespace Tyra;
inline unsigned stamp(){unsigned t;asm volatile("mfc0 %0,$9":"=r"(t)::"memory");return t;}
static Renderer view;
static StaticPipeline pipe;
static StaPipInfoBag info;
static M4x4 model(M4x4::Identity);
static StaPipColorBag paint;
static Color constant(90,145,111,128);
constexpr int span=(H10_FLAGS&64)?2520:(H8_OPT&4)?1260:768;
constexpr int bagCount=(3*7168+span-1)/span;
static StaPipBag bags[bagCount];
#if !H5_DIRECT
alignas(64) static Vec4 vertices[7168*3];
#endif
static Vec4 eye,look,up;
inline void init(){
    SifInitRpc(0);
    ChangeThreadPriority(GetThreadId(),0x40);
    RendererOptions opts{};
    opts.videoMode=VideoMode::NTSC;opts.displayMode=DisplayMode::Progressive480p;
    opts.colorDepth=ColorDepth::Bits32;opts.dither=true;
    opts.tripleBuffering=opts.widescreen=opts.envMap=opts.camFeed=false;
    view.init(opts);view.core.setFramePipeline(false);view.core.setFrameLimit(true);
    view.core.renderer3D.setFov(60.f);
    PlanesClipAlgorithm::clipMargin=-(view.core.getSettings().getNear()+.15f);
    pipe.setRenderer(&view.core);pipe.core.setVU1Clipping(true);
    info.model=&model;info.shadingType=TyraShadingFlat;
    info.frustumCulling=PipelineInfoBagFrustumCulling_Precise;
    info.fullClipChecks=true;info.dynLightPick=false;
    paint.single=&constant;
    for(int i=0;i<bagCount;i++){
        auto& b=bags[i];b.info=&info;b.color=&paint;
#if !H5_DIRECT
        b.vertices=vertices+span*i;
#endif
        b.immutableStreams=false;b.cacheWholeBody=false;b.bboxVersion=1;
    }
}
inline void begin(double x,double z,double y,double yaw,double pitch){
    double dx=std::cos(yaw),dz=std::sin(yaw),sn=std::sin(pitch),cs=std::cos(pitch);
    eye.set(float(x-16384),float(y),float(z-16384));
    look.set(eye.x+float(128*cs*dx),eye.y-float(128*sn),eye.z+float(128*cs*dz));
    up.set(float(sn*dx),float(cs),float(sn*dz));
    view.beginFrame(CameraInfo3D(&eye,&look,&up));
    view.renderer3D.usePipeline(pipe);
}
inline void send(unsigned n,Vec4* positions){
    for(unsigned i=0;n;i++){
        auto& b=bags[i];b.count=n>span?span:n;n-=b.count;
#if H5_DIRECT
        b.vertices=positions+span*i;
#else
        (void)positions;
#endif
        ++b.bboxVersion;
#if H7_VARIANT & 256
        // One draw lifetime. Allow StaPip to borrow the dynamic packages
        // without caching private copies of their mutable vertex data.
        assert(!b.immutableRegistered);
        b.registerImmutableStreams();
#endif
        pipe.core.render(&b);
    }
    pipe.core.flushDeferred();
}
inline void finish(){view.endFrame();}
}
