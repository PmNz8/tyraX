#pragma once
#include <tyra>

namespace flightbench {
void boot();
void begin();
void advance(Tyra::Pad& pad, bool menuOwnsPad);
void beforePresent();
void finish(Tyra::Engine& engine, Tyra::StaticPipeline& pipe, const Tyra::Vec4& eye, const Tyra::Vec4& at);
const char* flightHud();
const char* terrainHud();
}
