void captureFrame(Engine& engine, const char* name) {
  engine.renderer.core.synchronizeFrame();
  engine.renderer.core.sync.align2D();
  auto* fb = engine.renderer.core.gs.getPreviousRealFrameBuffer();
  if (!fb || fb->width > 1024 || !fb->width || !fb->height) fatal("Bad capture framebuffer");
  const unsigned w = fb->width, h = fb->height;
  if (fb->psm != 0 && fb->psm != 1 && fb->psm != 2) fatal("Unsupported capture pixel format");
  const unsigned bpp = fb->psm == 2 ? 2 : (fb->psm == 1 ? 3 : 4);
  std::vector<unsigned char> tga(18 + w*h*3);
  tga[2] = 2; tga[12] = w; tga[13] = w >> 8; tga[14] = h; tga[15] = h >> 8;
  tga[16] = 24; tga[17] = 0x20;
  static unsigned int band[16 * 1024] __attribute__((aligned(64)));
  for (unsigned y = 0; y < h; y += 16) {
    unsigned n = std::min(16u, h-y);
    if (!ps2_screenshot(band, fb->address/64, 0, y, w, n, fb->psm)) fatal("GS capture refused");
    FlushCache(0);
    auto* src = reinterpret_cast<const unsigned char*>(band);
    auto* dst = tga.data() + 18 + y*w*3;
    for (unsigned p = 0; p < n*w; ++p, src += bpp, dst += 3) {
      if (bpp == 2) {
        unsigned rgb = src[0] | (src[1] << 8);
        dst[0] = ((rgb >> 10) & 31) << 3;
        dst[1] = ((rgb >> 5) & 31) << 3;
        dst[2] = (rgb & 31) << 3;
      } else {
        dst[0] = src[2]; dst[1] = src[1]; dst[2] = src[0];
      }
    }
  }
  FILE* f = openLocal(name, "wb");
  if (!f || fwrite(tga.data(), 1, tga.size(), f) != tga.size()) fatal("Could not save capture");
  fclose(f);
}
