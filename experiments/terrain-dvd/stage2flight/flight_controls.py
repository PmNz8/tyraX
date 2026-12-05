"""Set the frozen demo's free-flight speeds while preserving the original controller."""
import os
from pathlib import Path

def apply_controls(fixture: Path):
    path = fixture / "src/terrain_game.cpp"
    source = path.read_text(encoding="utf-8")
    # Keep both the historic replay and the comparable 20/40 straight-line
    # fixtures. The survey is an additional benchmark-only input.
    original = "qdvd_game::fixedFlight(pose, frame,"
    if source.count(original) != 1:
        raise ValueError("Unexpected frozen replay hook")
    source = source.replace(original, "if (qdvd_game::pacedSpeed==120 || qdvd_game::pacedSpeed==140) "
        "terrain_survey::sample(pose,frame,qdvd_game::pacedSpeed,[](float x,float z){return terrainHeightAtScene(g_activeScene,x,z);}); "
        "else "+original)
    header = Path(__file__).with_name("survey.hpp")
    (fixture/"inc/survey.hpp").write_bytes(header.read_bytes())
    source = '#include "survey.hpp"\n' + source
    mark = "void TerrainGame::loop() {"
    assert source.count(mark) == 1
    source = source.replace(mark, '''extern "C" {
struct FlightSample { unsigned frame; float seconds, x, y, z; unsigned boost; };
volatile FlightSample terrainFlightSample{};
}
''' + mark)
    call = "    if (!updatePlayerEntity()) updatePlayer();"
    assert source.count(call) == 1
    source = source.replace(call, '''    // The frozen noclip walker multiplies its speed by 50 * frameDt.
    // Normalize its actual 3D direction, including diagonal and vertical input.
    if (PLAYER_INDEX >= 0 && PP_MODE(0) == 1) {
      auto& p = players[0];
      const float x = p.x, y = p.y, z = p.z;
      const bool boost = inputPressed(engine->pad, IA_ROLE_SPRINT);
      // A unit step preserves the native yaw/pitch, input curves and lock.
      // Both horizontal and vertical controls enter the same normalization.
      p.speeds[0] = p.speeds[1] = p.speeds[2] = 1.0F;
      updatePlayerEntity();
      const float dx = p.x - x, dy = p.y - y, dz = p.z - z;
      const float step = sqrtf(dx * dx + dy * dy + dz * dz);
      const float deflection = step / g_frameScale;
      // The unsigned PS2 stick endpoints use asymmetric raw values.
      const float magnitude = deflection >= 0.98F ? 1.0F : deflection;
      const float scale = step > 0.0F ?
          (boost ? 40.0F : 20.0F) * g_frameDt * magnitude / step : 0.0F;
      const float sx = dx * scale, sy = dy * scale, sz = dz * scale;
      p.x = x + sx; p.y = y + sy; p.z = z + sz;
      p.camLook.x += p.x - p.camPos.x;
      p.camLook.y += p.y - p.camPos.y;
      p.camLook.z += p.z - p.camPos.z;
      p.camPos = Vec4(p.x,p.y,p.z);
      cameraPosition = p.camPos;
      cameraLookAt = p.camLook;
      terrainFlightSample.seconds = terrainFlightSample.seconds + g_frameDt;
      terrainFlightSample.x = p.x; terrainFlightSample.y = p.y;
      terrainFlightSample.z = p.z; terrainFlightSample.boost = boost ? 1 : 0;
      terrainFlightSample.frame = terrainFlightSample.frame + 1;
    } else if (!updatePlayerEntity()) updatePlayer();''')
    if os.environ.get("TYRAX_FLIGHT_UNPACED") == "1":
        anchor = "if (!FRAME_LIMIT) engine->renderer.core.setFrameLimit(false);"
        assert source.count(anchor)==1
        source = source.replace(anchor,"engine->renderer.core.setFrameLimit(false);")
    path.write_text(source, encoding="utf-8", newline="\n")

