#pragma once

#include "terrain.hpp"

namespace fullmap {
class TerrainDebug {
 public:
  void toggleWire(Engine& engine, Scene& scene);
  void drawHud(Engine& engine, const std::array<unsigned, 3>& triangles, bool smooth);
  bool showHud = true;

 private:
  void makeWireMaterial(Engine& engine, const Scene& scene);
  void drawText(Engine& engine, const char* text, float y);
  StaPipTextureBag wireMaterial;
  std::vector<Vec4> wireUV;
  Sprite glyph, background;
  bool wireEnabled = false;
  bool fontReady = false;
};
}
