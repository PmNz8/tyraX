#include "terrain_debug.hpp"

namespace fullmap {
namespace {
constexpr int Texels = 64;
constexpr float Inset = 4.f;
constexpr char Atlas[] = "0123456789.FPSMBE/ACDGHIJKLNOQRTUVWXYZ?=-:";
constexpr float TextX = 16.f, Advance = 9.f;
}

void TerrainDebug::makeWireMaterial(Engine& engine, const Scene& scene) {
  // All faces map to the same three points. 128 preserves the vertex shade
  // under GS MODULATE. Only the narrow band along each edge darkens it.
  TextureBuilderData image;
  image.name = "Terrain edges";
  image.width = image.height = Texels;
  image.data = new u8[Texels * Texels * 4];
  for (int y = 0; y < Texels; ++y) {
    for (int x = 0; x < Texels; ++x) {
      const float u = x + 0.5f, v = y + 0.5f;
      const float edge = std::min({u - Inset, v - Inset, (Texels - u - v) * 0.707107f});
      const float fill = std::clamp(edge - 0.8f, 0.f, 1.f);
      u8* pixel = image.data + 4 * (y * Texels + x);
      pixel[0] = static_cast<u8>(12.f + fill * 116.f);
      pixel[1] = static_cast<u8>(24.f + fill * 104.f);
      pixel[2] = static_cast<u8>(34.f + fill * 94.f);
      pixel[3] = 128;
    }
  }
  wireMaterial.texture = engine.renderer.getTextureRepository().add(new Texture(&image));
  unsigned maxCorners = 0;
  for (const Tile& tile : scene.tiles)
    for (const Tier& tier : tile.tiers)
      maxCorners = std::max(maxCorners, tier.fixed.bag.count);
  const float a = Inset / Texels, b = 1.f - a;
  const Vec4 triangle[] = {Vec4(a, a, 1, 0), Vec4(b, a, 1, 0), Vec4(a, b, 1, 0)};
  wireUV.resize(maxCorners);
  for (unsigned i = 0; i < maxCorners; ++i) wireUV[i] = triangle[i % 3];
  wireMaterial.coordinates = wireUV.data();
}

void TerrainDebug::toggleWire(Engine& engine, Scene& scene) {
  if (!wireMaterial.texture) makeWireMaterial(engine, scene);
  wireEnabled = !wireEnabled;
  // The preceding frame has finished. Release old DMA span registrations
  // before changing a bag's texture stream. EE morph scratch uses it too.
  auto setMaterial = [this](Stream& stream) {
    stream.bag.releaseImmutableStreams();
    stream.bag.texture = wireEnabled ? &wireMaterial : nullptr;
  };
  for (Tile& tile : scene.tiles)
    for (Tier& tier : tile.tiers) setMaterial(tier.fixed);
  for (Stream& stream : scene.scratch) setMaterial(stream);
}

void TerrainDebug::drawText(Engine& engine, const char* text, float y) {
  float x = TextX;
  for (; *text; ++text, x += Advance) {
    const char* cell = std::strchr(Atlas, *text);
    if (!cell) continue;
    const int index = static_cast<int>(cell - Atlas);
    glyph.offset = Vec2((index % 32) * 16.f, (index / 32) * 8.f);
    glyph.position = Vec2(x, y);
    engine.renderer.renderer2D.render(glyph);
  }
}

void TerrainDebug::drawHud(Engine& engine, const std::array<unsigned, 3>& triangles, bool smooth) {
  if (!fontReady) {
    auto* texture = engine.renderer.getTextureRepository().add(FileUtils::fromCwd("hud/debugfont.png"));
    texture->addLink(glyph.id);
    texture->addLink(background.id);
    glyph.mode = background.mode = SpriteMode::MODE_REPEAT;
    glyph.size = Vec2(8.f, 8.f);
    glyph.scale = 1.25f;
    // Sample one solid texel inside the F in the existing TyraX HUD atlas.
    background.offset = Vec2(11.f * 16.f + 1.5f, 1.5f);
    background.size = Vec2(1.f, 1.f);
    background.color = Color(7.f, 11.f, 17.f, 104.f);
    fontReady = true;
  }
  char total[64], levels[64];
  std::snprintf(total, sizeof(total), "TRIS %u   MORPH %s   WIRE %s",
                triangles[0] + triangles[1] + triangles[2], smooth ? "ON" : "OFF",
                wireEnabled ? "ON" : "OFF");
  std::snprintf(levels, sizeof(levels), "LOD0 %u   LOD1 %u   LOD2 %u",
                triangles[0], triangles[1], triangles[2]);
  constexpr float PanelHeight = 32.f, BottomMargin = 12.f;
  const float top = engine.renderer.core.getSettings().getHeight() - BottomMargin - PanelHeight;
  background.position = Vec2(TextX - 5.f, top);
  background.drawSize = Vec2(10.f + Advance * std::max(std::strlen(total), std::strlen(levels)), PanelHeight);
  engine.renderer.renderer2D.render(background);
  drawText(engine, total, top + 4.f);
  drawText(engine, levels, top + 18.f);
}
}
