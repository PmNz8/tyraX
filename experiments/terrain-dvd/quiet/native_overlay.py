"""Native A transport overlay for timing on a read-only disc."""
from pathlib import Path
import shutil
from q4_overlay import overlay as apply_camera_harness

def overlay(project:Path,output:Path):
    apply_camera_harness(project,output)
    # Restore native update, terrain, collision, renderer inputs and scheduling.
    unit="src/gen/game_physics.gen.cpp"
    shutil.copyfile(project/unit,output/unit)
