#include "terrain.hpp"

int main() {
  using namespace fullmap;
  Info::writeLogsToFile=true;
  EngineOptions opt;opt.writeLogsToFile=true;opt.showBanner=false;
  opt.videoMode=VideoMode::PAL;opt.displayMode=DisplayMode::Progressive480p;
  opt.widescreen=true;opt.colorDepth=ColorDepth::Hybrid;opt.dither=true;
  opt.envMapTarget=false;opt.camFeedTarget=false;opt.loadUsbKbdMouse=true;
  Engine engine(opt);
  engine.run(&flight(engine));
  return 0;
}
