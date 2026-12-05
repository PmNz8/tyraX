"""Apply the Q terrain path to the two translation units of the frozen A flight fixture."""
from pathlib import Path
from disc_guard import apply_disc_guard


def inject(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError(f"Expected one frozen source anchor: {anchor[:80]}")
    return text.replace(anchor, replacement)


def overlay(project: Path, outSource: Path):
    for unit in ("src/terrain_game.cpp", "src/gen/game_physics.gen.cpp"):
        source = (project / unit).read_text(encoding="utf-8")
        include = '#include "game_runtime.gen.hpp"'
        if unit.endswith("game_physics.gen.cpp"):
            source = inject(source, include, include + '\n#include "qdvd_runtime.hpp"')
            for name, prefix in (
                ("resetTerrainChunks()", """
  terrainChunksX = terrainChunksZ = terrainDrawRectCount = 0;
  qdvd_game::startup();
  return;"""),
                ("settleTerrainChunks()", "\n  return;"),
                ("updateTerrainChunks(float focusX, float focusZ,", None),
                ("renderTerrain()", """
  if (!infoBag) return;
  qdvd_game::render(engine, infoBag.get(), cameraPosition, cameraLookAt,
      [&](Tyra::StaPipBag* bag) { renderWorldBag(bag); });
  return;"""),
            ):
                target = "void TerrainGame::" + name
                assert source.count(target) == 1
                end = source.index("{", source.index(target)) + 1
                source = source[:end] + (prefix if prefix is not None else "\n  return;") + source[end:]
        else:
            source = inject(source, include, include + '\n#include "qdvd_stats.hpp"')
            source = inject(source, "void TerrainGame::loop() {", """void TerrainGame::loop() {
  if (qdvd_game::qdvd_mailbox.state == 1) return;""")
            source = inject(source, "    startFrame();", """    qdvd_game::enableLong();
    startFrame();""")
            source = inject(source, "cfg.fixedPose) : frame;", "cfg.fixedPose) : qdvd_game::routeIndex(frame);")
            source = inject(source, "    const auto pose = terrain_benchmark::sample(", "    auto pose = terrain_benchmark::sample(")
            source = inject(source, "    row.stage = static_cast<uint8_t>(pose.stage);", """
    qdvd_game::fixedFlight(pose, frame, [](float x,float z) { return terrainHeightAtScene(g_activeScene,x,z); });
    row.stage = static_cast<uint8_t>(pose.stage);""")
            source = inject(source, "if ((frame & 7u) == 0 || frame + 1 == limit)",
                            "if ((frame % (qdvd_game::longRun ? 32u : 8u)) == 0 || frame + 1 == limit)")
            anchor = "  engine->renderer.endFrame();"
            source = inject(source, anchor, anchor + "\n  qdvd_game::submitted();")
            anchor = "    if (frame < capacity) samples[frame] = row;"
            source = inject(source, anchor, """    qdvd_game::record(frame, limit, row, memoryCount ? &memory[memoryCount - 1] : nullptr);
""" + anchor)
            anchor = "      finished = true;"
            source = inject(source, anchor, """      qdvd_game::finish(bootTicks, drainTicks, dropped, memoryDropped);
""" + anchor)
        path = outSource / unit
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8", newline="\n")
    apply_disc_guard(project, outSource)
