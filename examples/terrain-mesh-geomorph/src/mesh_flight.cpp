#include "terrain.hpp"
#include "terrain_debug.hpp"
#include <kernel.h>
#include <delaythread.h>

namespace fullmap {
FILE* openLocal(const char* name,const char* mode) {
  const auto path=FileUtils::fromCwd(name);
  for(int i=0;i<5;++i) {
    if(FILE* f=fopen(path.c_str(),mode)) return f;
    if(*mode=='r') break;
    DelayThread(4000);
  }
  return nullptr;
}
[[noreturn]] void fatal(const char* message) {
  if(auto* f=openLocal("failure.txt","wb")) {fputs(message,f);fclose(f);}
  for(;;) SleepThread();
}
u32 ticks() {
  u32 value; asm volatile("mfc0 %0, $9" : "=r"(value) : : "memory"); return value;
}
struct Draw {
  Stream* stream;
  float weight;
};

class GameRun : public Game {
 public:
  explicit GameRun(Engine& e):engine(e) {}
  void init() override {
    model.identity();
    info.model=&model;info.frustumCulling=PipelineInfoBagFrustumCulling_Precise;
    info.fullClipChecks=true;info.shadingType=TyraShadingFlat;info.blendingEnabled=false;
    info.dynamicLightReceive=false;info.spotLit=false;info.fogDisabled=true;
    engine.renderer.core.setFramePipeline(false);
    engine.renderer.core.setFrameYield(false);
    engine.renderer.setFrameLimit(true);
    engine.renderer.setClearScreenColor(Color(44,105,167,128));
    pipe.setRenderer(&engine.renderer.core);pipe.core.setVU1Clipping(true);
    pipe.core.setResidentClasses(StaPipQBufferRenderer::StaPipClassColor |
                                 StaPipQBufferRenderer::StaPipClassTextureColor);
    terrainvu::install(pipe,true);
    engine.renderer.renderer3D.usePipeline(pipe);
    scene.load(info);
  }

  void loop() override {
    const Pose pose=manual();
    const Vec4 up(0,1,0);
    engine.renderer.beginFrame(CameraInfo3D(&pose.eye,&pose.look,&up));
    const Plane* planes=engine.renderer.core.renderer3D.frustumPlanes.getAll();
    unsigned visible=0;
    std::array<unsigned,3> triangles{};
    for(auto& tile:scene.tiles) {
      if(CoreBBox::frustumCheckAABB(planes,tile.lo,tile.hi)==OUTSIDE_FRUSTUM) continue;
      const float d2=distance2(tile,pose.eye);
      const int level=levelAt(d2);
      auto& stream=tile.tiers[level];
      draws[visible++]={&stream,level<2?weightAt(d2,level):-1.f};
      if(debug.showHud) triangles[level]+=stream.bag.count/3;
    }
    pipe.core.beginSubmissionBatch();
    for(unsigned i=0;i<visible;++i) {
      terrainvu::weight(pipe,draws[i].weight);
      pipe.core.render(&draws[i].stream->bag);
    }
    pipe.core.endSubmissionBatch();
    if(debug.showHud) debug.drawHud(engine,triangles);
    engine.renderer.endFrame();
    engine.renderer.core.sync.align3D();
  }
 private:
  Pose manual() {
    auto& pad=engine.pad; auto& kb=engine.kbdMouse;
    const auto& clicked = pad.getClicked();
    if (clicked.Square || kb.isKeyClicked(0x19)) debug.toggleWire(engine, scene);  // V
    if (clicked.Triangle || kb.isKeyClicked(0x11)) debug.showHud = !debug.showHud; // N
    if(pad.getClicked().Start || kb.isKeyClicked(0x15)) {
      eye=Vec4(112,290,416); yaw=-0.234f; pitch=0.072f;
    }
    const u32 now=ticks();
    const float dt=lastInput?std::clamp((now-lastInput)/294912000.f,0.f,.1f):1.f/60.f;
    lastInput=now;
    auto axis=[](u8 value){float v=(static_cast<int>(value)-128)/127.f;return fabsf(v)<.14f?0.f:v;};
    auto move=pad.getLeftJoyPad(), turn=pad.getRightJoyPad(); const auto& mouse=kb.getMouse();
    yaw+=axis(turn.h)*2.5f*dt + mouse.dx*.0025f;
    pitch=std::clamp(pitch-axis(turn.v)*1.8f*dt-mouse.dy*.0025f,-1.48f,1.48f);
    float forward=std::clamp(-axis(move.v)+kb.isKeyDown(0x1a)-kb.isKeyDown(0x16),-1.f,1.f);
    float right=std::clamp(axis(move.h)+kb.isKeyDown(0x07)-kb.isKeyDown(0x04),-1.f,1.f);
    const auto& held=pad.getPressed();
    float lift=std::clamp((held.R1?1:0)-(held.L1?1:0)+kb.isKeyDown(0x2c)-kb.isKeyDown(0x08),-1,1);
    const float scale=(held.R2 || kb.isKeyDown(0xe1)?1000.f:240.f)*dt;
    const float sy=sinf(yaw), cy=cosf(yaw), sp=sinf(pitch),cp=cosf(pitch);
    Vec4 dir(sy*cp,sp,-cy*cp);
    const float dx=forward*dir.x+right*cy,dy=forward*sp+lift,dz=forward*dir.z+right*sy;
    const float stepScale=scale/std::max(1.f,sqrtf(dx*dx+dy*dy+dz*dz));
    eye.x+=dx*stepScale;eye.y+=dy*stepScale;eye.z+=dz*stepScale;
    return {eye,Vec4(eye.x+dir.x,eye.y+dir.y,eye.z+dir.z)};
  }
  Engine& engine;
  Scene scene;
  StaticPipeline pipe;
  M4x4 model;
  StaPipInfoBag info;
  std::array<Draw,Tiles> draws;
  Vec4 eye{112,290,416};
  float yaw=-.234f,pitch=.072f;
  u32 lastInput=0;
  TerrainDebug debug;
};
Game& flight(Engine& engine) {
  static GameRun game(engine);
  return game;
}
}
