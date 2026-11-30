"""Recreate the editable 4096 m, 64-tile project used by the morph baker."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile


HERE = Path(__file__).resolve().parent


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--editor", required=True, type=Path)
    args = parser.parse_args()
    editor = args.editor.resolve(strict=True)
    dest = args.destination.resolve()
    if dest.exists():
        parser.error(f"Choose a new directory. {dest} already exists.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tiles = json.loads((HERE / "tiles.json").read_text())
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".terrain-tiles-") as work:
        subprocess.run([str(editor), "--new", dest.name, work, "4096", "4096", "fpp", "1",
                        "--no-terrain"], check=True)
        project = Path(work) / dest.name
        manifest = next(project.glob("*.tyra"))
        data = json.loads(manifest.read_text(encoding="utf-8-sig"))
        data["settings"].update(meshLodDistance=512, lightDir=[0.37, 0.82, 0.44],
                                ambient=0.55, diffuse=0.45, keyboardMouse=True)
        scene = data["scenes"][0]
        scene["objects"] = []
        for file in (project / "objects").glob("*.json"):
            obj = json.loads(file.read_text(encoding="utf-8-sig"))
            if obj["type"] == "player":
                obj["position"] = [-48, 209.3, -48]
                obj.setdefault("player", {}).update(mode="noclip", walkSpeed=40)
                save(file, obj)
                scene["objects"].append(obj["id"])
        target = project / "res/models/teren"
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(HERE / "tile-sources.zip") as archive:
            (target / "teren.mtl").write_bytes(archive.read("teren.mtl"))
            for tile in tiles:
                name = tile["name"]
                objname = name + ".obj"
                (target / objname).write_bytes(archive.read(objname))
                obj = dict(id=tile["id"], name=name, type="model", position=tile["position"],
                           rotation=[0, 0, 0], scale=[1, 1, 1], color=[0.85]*3, physics=False,
                           collision="mesh", model="res/models/teren/" + objname,
                           editorGroup="import-teren")
                save(project / "objects" / (obj["id"] + ".json"), obj)
                scene["objects"].append(obj["id"])
        save(manifest, data)
        subprocess.run([str(editor), "--refresh-gen", str(project)], check=True)
        project.rename(dest)
    print(f"Open {dest / manifest.name} in TyraX or pass the project to bake.cjs.")


if __name__ == "__main__":
    main()
