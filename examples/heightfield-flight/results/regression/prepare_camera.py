"""Prepare a private copy of a generated heightfield-flight game for cold boot testing."""
import argparse
import shutil
from pathlib import Path


def insert_once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError(f"Unrecognized game source at {anchor!r}")
    return text.replace(anchor, replacement)


def prepare(source, target, banks=None, counters=False):
    target.mkdir(parents=True, exist_ok=False)
    for folder in ("src", "inc", "res", ".res-baked", "objects"):
        shutil.copytree(source / folder, target / folder)
    for file in ("Makefile", "user.mk", *[p.name for p in source.glob("*.tyra")]):
        shutil.copyfile(source / file, target / file)
    game = target / "src/terrain_game.cpp"
    terrain = target / "src/height_flight.cpp"
    code = game.read_text(encoding="utf-8")
    mesh = terrain.read_text(encoding="utf-8")
    historical = "expandedBufferSlots" not in mesh
    boot = code.index("void TerrainGame::bootFirstScene()")
    start = code.index("  if (!heightflight::load()) {", boot)
    end = code.index("\n  }", start) + len("\n  }")
    if "Matched camera pose from the running game" not in code:
        pose = """
  players[0].x = 0x1.8b80f6p+2F;
  players[0].y = 0x1.e843aap+7F;
  players[0].z = -0x1.4710d0p+8F;
  players[0].yaw = 0x1.4e905ep+4F;
  players[0].pitch = 0x1.0ba9bep-1F;"""
        code = code[:end] + pose + code[end:]
    if banks is not None:
        code = insert_once(code, "if (!heightflight::load())", f"if (!heightflight::load({{384,{banks}}}))")
    if counters:
        decl = """extern "C" {
unsigned cameraRows[64][26]{};
unsigned cameraRowsReady=0, cameraHash=0, cameraBanks=0, cameraLimit=0;
}
"""
        stats = ("0,0,0,s.rebuilt,0,0,0,0" if historical else
                 "s.cacheMisses,s.nativePrepared,s.morphUpdates,s.packWrites,s.surfaceRepacks,s.bufferRecycles,s.poolFences,s.poolFenceTicks")
        code = decl + code
        anchor = "void TerrainGame::loop() {"
        capture = """
  static unsigned previous=0, first=0, frames=0;
  unsigned now;
  asm volatile("mfc0 %0,$9" : "=r"(now) :: "memory");
  const auto& s=heightflight::stats();
  if (s.triangles && !first) first=now;
  if (first && now-first>=3U*294912000U && cameraRowsReady<64 && previous) {
    const unsigned row[]={++frames,now-previous,s.triangles,
      s.drawn[0],s.drawn[1],s.drawn[2],s.drawn[3],s.drawn[4],s.drawn[5],s.drawn[6],
      s.selected[0],s.selected[1],s.selected[2],s.selected[3],s.selected[4],s.selected[5],s.selected[6],
      COUNTERS,cameraHash};
    static_assert(sizeof(row)==sizeof(cameraRows[0]));
    for (unsigned i=0;i<26;++i) cameraRows[cameraRowsReady][i]=row[i];
    ++cameraRowsReady;
  }
  previous=now;
"""
        code = insert_once(code, anchor, anchor + capture.replace("COUNTERS", stats))
        # Mask nothing. The timing windows include both HUDs; the following frames
        # suppress only their text at the source for a full-viewport pixel comparison.
        header = target / "inc/game_runtime.gen.hpp"
        hud = header.read_text(encoding="utf-8")
        anchor = "inline void drawHudText(Engine* engine, const char* s, float x, float y) {"
        header.write_text('extern "C" unsigned cameraRowsReady;\n' +
                          insert_once(hud, anchor, anchor+"\n  if (::cameraRowsReady==64) return;"),encoding="utf-8")
        mesh = 'extern "C" { extern unsigned cameraHash,cameraBanks,cameraLimit; }\n'+mesh
        mesh = insert_once(mesh,"++s.frame;", "cameraHash=2166136261U; ++s.frame;")
        anchor="if (mask!=AllQuadrants) {"
        mesh=insert_once(mesh,anchor,anchor+"\n    cameraHash=(cameraHash^key)*16777619U; cameraHash=(cameraHash^mask)*16777619U;")
        if not historical:
            mesh=insert_once(mesh,"m.bufferBytes=s.bankBytes();","cameraBanks=s.banks.size(); cameraLimit=s.config.expandedBufferSlots; m.bufferBytes=s.bankBytes();")
        terrain.write_text(mesh,encoding="utf-8")
    game.write_text(code,encoding="utf-8")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--banks",type=int)
    parser.add_argument("--counters",action="store_true")
    args=parser.parse_args()
    prepare(args.source,args.destination,args.banks,args.counters)
