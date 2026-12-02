#include "height_flight.hpp"
#include <cstdio>
#include <cstdlib>
#include <kernel.h>
#include <screenshot.h>

using namespace Tyra;

namespace {
FILE* openLocal(const char* name, const char* mode) {
  return std::fopen(FileUtils::fromCwd(name).c_str(), mode);
}

void capture(Engine& engine, const char* name, bool displayed) {
  auto& gs = engine.renderer.core.gs;
  const auto* fb = displayed ? gs.getPreviousRealFrameBuffer() : gs.getCurrentFrameBuffer();
  auto* file = openLocal(name, "wb");
  if (!file || !fb || fb->psm != 0 || fb->width != 448 || fb->height != 448)
    std::abort();
  std::fprintf(file, "P6\n448 448\n255\n");
  alignas(64) static u32 band[448 * 16];
  static u8 rgb[448 * 16 * 3];
  for (int y = 0; y < 448; y += 16) {
    if (!ps2_screenshot(band, fb->address / 64, 0, y, 448, 16, fb->psm))
      std::abort();
    FlushCache(0);
    for (unsigned i = 0; i < 448 * 16; ++i) {
      rgb[3*i] = band[i];
      rgb[3*i+1] = band[i] >> 8;
      rgb[3*i+2] = band[i] >> 16;
    }
    if (std::fwrite(rgb, 1, sizeof(rgb), file) != sizeof(rgb)) std::abort();
  }
  std::fclose(file);
}

class Probe : public Game {
 public:
  explicit Probe(Engine& engine) : e(engine) {}
  void init() override {
    if (!heightflight::load()) std::abort();
    if (auto* flag = openLocal("three-quarters", "rb")) {
      std::fclose(flag);
      heightflight::updateLodInput({true, false, false, false}, true);
    }
    model.identity();
    info.model = &model;
    info.frustumCulling = PipelineInfoBagFrustumCulling_Precise;
    info.fullClipChecks = true;
    info.shadingType = TyraShadingGouraud;
    info.blendingEnabled = false;
    info.dynamicLightReceive = false;
    info.spotLit = false;
    info.fogDisabled = true;
    e.renderer.core.setFramePipeline(false);
    e.renderer.core.setFrameYield(false);
    e.renderer.setFrameLimit(false);
    e.renderer.setClearScreenColor(Color(44, 105, 167, 128));
    pipe.setRenderer(&e.renderer.core);
    pipe.core.setVU1Clipping(true);
    pipe.core.setResidentClasses(StaPipQBufferRenderer::StaPipClassColor);
    e.renderer.renderer3D.usePipeline(pipe);
  }
  void loop() override {
    const unsigned step = frame % 40;
    const float x = -400.f + 19.f * step, z = 300.f - 13.f * step;
    Vec4 eye(x, heightflight::height(x,z) + 19.f, z);
    Vec4 look(x + 17.5f, eye.y - 6.f, z - 50.f), up(0,1,0);
    e.renderer.beginFrame(CameraInfo3D(&eye, &look, &up));
    heightflight::draw(pipe, info, eye, e.renderer.core.renderer3D.frustumPlanes.getAll());
    e.renderer.endFrame();
    e.renderer.core.sync.align3D();
    if (frame++ == 40) {
      e.renderer.core.sync.align2D();
      capture(e, "displayed.ppm", true);
      capture(e, "other.ppm", false);
      auto* done = openLocal("probe.done", "wb");
      if (!done) std::abort();
      std::fclose(done);
      for (;;) SleepThread();
    }
  }
 private:
  Engine& e;
  StaticPipeline pipe;
  M4x4 model;
  StaPipInfoBag info;
  unsigned frame = 0;
};
}

int main() {
  EngineOptions options;
  options.videoMode = VideoMode::Auto;
  options.displayMode = DisplayMode::Progressive480p;
  options.widescreen = false;
  options.colorDepth = ColorDepth::Bits32;
  options.dither = true;
  options.envMapTarget = options.camFeedTarget = false;
  options.showBanner = options.loadUsbKbdMouse = false;
  Engine engine(options);
  static Probe probe(engine);
  engine.run(&probe);
}
