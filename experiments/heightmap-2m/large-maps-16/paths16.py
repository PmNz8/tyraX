"""Paths shared by the optical experiment, the asset packer and the recovery tools."""
import hashlib
import json
import os
from pathlib import Path


D = Path(__file__).resolve().parent
PARENT = D.parent / "large-maps-15"
WORK = Path(os.environ["H2WORK"]).resolve()
RESULTS = Path(os.environ["H9_RESULTS"]).resolve()
OUT = WORK.parent
GATE = Path(os.environ["H16_BASE"]).resolve()
MEDIA = Path(os.environ["H9_MEDIA"]).resolve()
MAP = Path(os.environ["H2SRC"]).resolve()
MODELS = Path(os.environ["H16_MODELS"]).resolve()
TAG = "TyraX_H2_duze_mapy_etap16"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def world_for(arm):
    key=read_json(RESULTS/arm/"build.json").get("catalogue16","default")
    return RESULTS/("world.json" if key=="default" else f"catalogues/{key}.json")


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
