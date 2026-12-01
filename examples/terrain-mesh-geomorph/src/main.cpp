#include "terrain.hpp"
#include "terrain_debug.hpp"
#include <screenshot.h>
#include <kernel.h>
#include <delaythread.h>

namespace fullmap {
enum class Run { Play, Perf, Visual };
struct Config {Run mode=Run::Play; Arm arm=Arm::VU; int blocks=3;};
const char* label(Arm arm) {return arm==Arm::VU?"vu":arm==Arm::EE?"ee":"hard";}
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
#include "frame_capture.inc"
Config readConfig() {
  Config cfg;
  char m[20]="play", a[20]="vu";
  if(FILE* f=openLocal("run.cfg","rb")) {fscanf(f,"%19s %19s %d",m,a,&cfg.blocks);fclose(f);}
  if(!strcmp(m,"perf")) cfg.mode=Run::Perf;
  else if(!strcmp(m,"visual")) cfg.mode=Run::Visual;
  else if(strcmp(m,"play")) fatal("Use play, visual or perf with hard, ee or vu");
  if(!strcmp(a,"hard")) cfg.arm=Arm::Hard;
  else if(!strcmp(a,"ee")) cfg.arm=Arm::EE;
  else if(strcmp(a,"vu")) fatal("Unknown terrain renderer");
  cfg.blocks=std::clamp(cfg.blocks,1,99);
  return cfg;
}
bool capturePose(unsigned step) {
  return step==0 || (step>=7 && step<=14) || (step>=72 && step<=77)
      || step==84 || step==168 || step==180 || step==205 || step==235 || step==260
      || step==278 || step==300 || step==328;
}
void writeText(const char* name,const char* text) {
  FILE* f=openLocal(name,"wb");
  if(!f) fatal(name);
  fputs(text,f);
  if(fclose(f)) fatal(name);
}
void marker(const char* which,int block) {
  char name[64]; snprintf(name,sizeof(name),"%s_%d.stamp",which,block);writeText(name,"ok\n");
}
struct Row {
  unsigned visible,active,levels[3],triangles,morphed,hash;
  u32 prep,frame,period;
};
struct Draw { Stream* stream; float weight; };
struct Selection { u8 id,level; float d2; };

class GameRun : public Game {
 public:
  GameRun(Engine& e,Config c):engine(e),cfg(c),smooth(c.arm!=Arm::Hard) {
    // An interactive hard start can switch on morphing at any time. The
    // dedicated hard benchmark still loads only the base asset.
    if (cfg.mode == Run::Play && cfg.arm == Arm::Hard) cfg.arm = Arm::VU;
  }
  size_t availableBytes() {return static_cast<size_t>(engine.info.getAvailableRAM()*1048576.f);}
  void init() override {
    if(cfg.mode!=Run::Play) {
      writeText("memory.csv","arm,stage,block,free_bytes,used_bytes,fixed_stream_bytes,morph_source_bytes,scratch_bytes\n");
      memory("engine",-1,availableBytes());
    }
    model.identity();
    info.model=&model;info.frustumCulling=PipelineInfoBagFrustumCulling_Precise;
    info.fullClipChecks=true;info.shadingType=TyraShadingFlat;info.blendingEnabled=false;
    info.dynamicLightReceive=false;info.spotLit=false;info.fogDisabled=true;
    engine.renderer.core.setFramePipeline(false);
    engine.renderer.core.setFrameYield(false);
    engine.renderer.setFrameLimit(cfg.mode==Run::Play);
    engine.renderer.setClearScreenColor(Color(44,105,167,128));
    pipe.setRenderer(&engine.renderer.core);pipe.core.setVU1Clipping(true);
    unsigned classes = StaPipQBufferRenderer::StaPipClassColor;
    if (cfg.mode == Run::Play) classes |= StaPipQBufferRenderer::StaPipClassTextureColor;
    pipe.core.setResidentClasses(classes);
    if(cfg.arm==Arm::VU) terrainvu::install(pipe, cfg.mode == Run::Play);
    engine.renderer.renderer3D.usePipeline(pipe);
    if(cfg.mode!=Run::Play) memory("renderer",-1,availableBytes());
    scene.load(cfg.arm,info);
    if(cfg.mode!=Run::Play) memory("assets",-1,availableBytes());
    if(cfg.mode==Run::Perf) {
      writeText("timing.csv","block,arm,step,segment,x,y,z,visible,active,lod0,lod1,lod2,triangles,morph_corners,selection_hash,prepare_ticks,frame_ticks,period_ticks\n");
      block=-1;
    }
  }

  void loop() override {
    const bool play=cfg.mode==Run::Play;
    const bool timed=cfg.mode==Run::Perf;
    if(timed && step==0 && block>=0) marker("start",block);
    const u32 start=ticks();
    auto& r=rows[step];r={};
    if(step) r.period=start-prevStart-prevExtra;
    prevStart=start;
    const Pose pose=play?manual():scene.route[step];
    const Vec4 up(0,1,0);
    engine.renderer.beginFrame(CameraInfo3D(&pose.eye,&pose.look,&up));
    const Plane* planes=engine.renderer.core.renderer3D.frustumPlanes.getAll();
    const u32 beginPrep=ticks();
    unsigned slots=0;
    for(unsigned i=0;i<Tiles;++i) {
      Tile& tile=scene.tiles[i];
      if(CoreBBox::frustumCheckAABB(planes,tile.lo,tile.hi)==OUTSIDE_FRUSTUM) continue;
      const float d2=distance2(tile,pose.eye);
      int level=levelAt(d2);
      const unsigned ix=r.visible++;
      selected[ix]={static_cast<u8>(i),static_cast<u8>(level),d2};
      auto& s=tile.tiers[level].fixed;
      draws[ix]={&s,-1.f};
      if(cfg.arm!=Arm::Hard) {
        float t=smooth?weightAt(d2,level):0;
        if(cfg.arm==Arm::VU) {
          if(level<2) draws[ix].weight=t;
        } else if(t>0.f) {
          draws[ix].stream=&scene.deform(tile,level,t,slots++,info);
        }
      }
    }
    r.prep=ticks()-beginPrep;
    pipe.core.beginSubmissionBatch();
    for(unsigned i=0;i<r.visible;++i) {
      if(cfg.arm==Arm::VU) terrainvu::weight(pipe,draws[i].weight);
      pipe.core.render(&draws[i].stream->bag);
    }
    pipe.core.endSubmissionBatch();
    if (play && debug.showHud) {
      std::array<unsigned, 3> triangles{};
      for (unsigned i = 0; i < r.visible; ++i)
        triangles[selected[i].level] += draws[i].stream->bag.count / 3;
      debug.drawHud(engine, triangles, smooth);
    }
    engine.renderer.endFrame();
    engine.renderer.core.sync.align3D();
    u32 end=ticks();
    r.frame=end-start;
    if(timed && step==Frames-1 && block>=0) marker("end",block);
    if(play) return;
    // Collect matched counters after the completion fence; squared band gates and
    // hashes used solely for reporting are never charged to any arm's work.
    r.hash=2166136261u;
    for(unsigned i=0;i<r.visible;++i) {
      const auto& sel=selected[i];
      const auto n=draws[i].stream->bag.count;
      ++r.levels[sel.level]; r.triangles+=n/3;
      float lo=sel.level==0?448.f:960.f;
      bool inBand=sel.level<2 && sel.d2>lo*lo;
      r.active+=inBand; if(inBand && cfg.arm!=Arm::Hard) r.morphed+=n;
      r.hash=(r.hash^(static_cast<unsigned>(sel.id)*8u+sel.level*2u+inBand))*16777619u;
    }
    if(cfg.mode==Run::Visual && capturePose(step)) {
      char path[48];snprintf(path,sizeof(path),"%s_%04u.tga",label(cfg.arm),step);
      captureFrame(engine,path);
    }
    minFree=std::min(minFree,availableBytes());
    prevExtra=ticks()-end;
    if(++step<Frames) return;
    memory("route_min",block,minFree);
    memory("route_end",block,availableBytes());
    if(timed && block>=0) saveRoute();
    ++block;step=0;minFree=32u*1024u*1024u;
    if(cfg.mode==Run::Visual || block==cfg.blocks) {
      writeText("done.txt","complete\n");
      for(;;) SleepThread();
    }
  }
 private:
  Pose manual() {
    auto& pad=engine.pad; auto& kb=engine.kbdMouse;
    const auto& clicked = pad.getClicked();
    if (clicked.Select || kb.isKeyClicked(0x10)) smooth = !smooth;           // M
    if (clicked.Square || kb.isKeyClicked(0x19)) debug.toggleWire(engine, scene);  // V
    if (clicked.Triangle || kb.isKeyClicked(0x11)) debug.showHud = !debug.showHud; // N
    if(pad.getClicked().Start || kb.isKeyClicked(0x15)) {
      eye=Vec4(112,290,416); yaw=-0.234f; pitch=0.072f;
    }
    const float dt=lastInput?std::clamp((prevStart-lastInput)/294912000.f,0.f,.1f):1.f/60.f;
    lastInput=prevStart;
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
    return {eye,Vec4(eye.x+dir.x,eye.y+dir.y,eye.z+dir.z),3};
  }
  void memory(const char* stage,int num,size_t available) {
    FILE* f=openLocal("memory.csv","ab");
    if(!f) fatal("memory.csv");
    fprintf(f,"%s,%s,%d,%u,%u,%u,%u,%u\n",label(cfg.arm),stage,num,(unsigned)available,
      32u*1024u*1024u-(unsigned)available,(unsigned)scene.fixedBytes,(unsigned)scene.sourceBytes,(unsigned)scene.temporaryBytes);
    if(fclose(f)) fatal("memory.csv close");
  }
  void saveRoute() {
    FILE* f=openLocal("timing.csv","ab");
    if(!f) fatal("timing.csv");
    static char outputBuffer[65536];setvbuf(f,outputBuffer,_IOFBF,sizeof(outputBuffer));
    for(unsigned i=0;i<Frames;++i) {
      const Row& r=rows[i];const Pose& p=scene.route[i];
      fprintf(f,"%d,%s,%u,%d,%.3f,%.3f,%.3f,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",
        block,label(cfg.arm),i,p.segment,p.eye.x,p.eye.y,p.eye.z,
        r.visible,r.active,r.levels[0],r.levels[1],r.levels[2],r.triangles,r.morphed,r.hash,
        (unsigned)r.prep,(unsigned)r.frame,(unsigned)r.period);
    }
    if(fclose(f)) fatal("timing.csv close");
  }
  Engine& engine;Config cfg;
  Scene scene;StaticPipeline pipe; M4x4 model;StaPipInfoBag info;
  std::array<Row,Frames> rows;
  std::array<Draw,Tiles> draws;
  std::array<Selection,Tiles> selected;
  Vec4 eye{112,290,416};
  float yaw=-.234f,pitch=.072f;
  u32 prevStart=0,prevExtra=0,lastInput=0;
  size_t minFree=32u*1024u*1024u;
  unsigned step=0;
  int block=0;
  TerrainDebug debug;
  bool smooth;
};
}
int main() {
  using namespace fullmap;
  const Config cfg=readConfig();
  Info::writeLogsToFile=true;
  EngineOptions opt;opt.writeLogsToFile=true;opt.showBanner=false;
  opt.videoMode=VideoMode::PAL;opt.displayMode=DisplayMode::Progressive480p;
  opt.widescreen=true;opt.colorDepth=ColorDepth::Hybrid;opt.dither=true;
  opt.envMapTarget=false;opt.camFeedTarget=false;opt.loadUsbKbdMouse=cfg.mode==Run::Play;
  Engine engine(opt);
  static GameRun game(engine,cfg);engine.run(&game);
  return 0;
}
