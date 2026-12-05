"""Use the pinned editor and real terrain to regenerate candidate files for hash recovery."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess


def main(args):
    parent = args.parent.resolve()
    project = parent / "t2m"
    if project.exists():
        raise FileExistsError(project)
    parent.mkdir(parents=True, exist_ok=True)
    editor = args.editor.resolve(strict=True)
    subprocess.run([editor, "--new", "t2m", parent, "1024", "1024", "fpp", "1"], check=True)
    config = project / "t2m.tyra"
    data = json.loads(config.read_bytes())
    settings = data["settings"]
    settings["terrainDetail"] = 512
    inputs = args.inputs.resolve()
    shutil.copyfile(inputs / "stage1/reference_native/reference/scene/terrain-main.heights",
                    project / "terrain-main.heights")
    if args.assets:
        # This second donor adds documented settings and the shipped material.
        # The cooked texture is an input to template generation only.
        game = inputs / "stage3/game/Skalna-Dolina-etap3.elf"
        card_ids = set(re.findall(rb"/BATYRA-(\d{3})(\d{2})\x00", game.read_bytes()))
        if len(card_ids) != 1:
            raise ValueError("The shipped game does not identify a unique memory card directory.")
        first, last = next(iter(card_ids))
        settings.update(titleId=f"TYRA_{first.decode()}.{last.decode()}", videoSystem="ntsc",
                        displayMode="progressive", terrainViewDistance=256, terrainLodDistance=96,
                        terrainMaterial="res/materials/skalna-base.mtl")
        dest = project / "res/materials"
        dest.mkdir(exist_ok=True)
        for name in ("skalna-base.mtl", "skalna-albedo-128.png"):
            shutil.copyfile(args.assets / "MATERIALS" / name.upper(), dest / name)
    config.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    with (parent / "build.log").open("wb") as log:
        subprocess.run([editor, "--build", project], stdout=log, stderr=subprocess.STDOUT, check=True)
    print(project)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("editor", "inputs", "parent"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--assets", type=Path, help="Apply the documented native settings and shipped material.")
    main(parser.parse_args())
