"""Make 480 px tiles of the Approach targets (mood board rows orbit and high flight) and of the scene frames
`orbit` and `high` of the first look, for the shot-reviewer. Tiles go to project/approach/artifacts/targets/ (not
in Git: the mood pictures stay on this machine).

Usage: .venv/bin/python three/scenes/synth_borg/tools/approach_targets.py
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "project"
BOARD = ROOT / "moodboard/artifacts/board"
OUT = ROOT / "approach/artifacts/targets"
TARGETS = ["mood-09", "mood-03", "mood-04", "film-01", "film-04", "coruscant-01", "blender-c"]   # direction-1.md
FRAMES = ["orbit", "high"]                                                                       # first-look-round1.md


def tile(src, dst):
    image = Image.open(src).convert("RGB")
    image.thumbnail((480, 480 * image.height // image.width + 1))
    image.save(dst)
    print(dst.relative_to(ROOT), image.size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pictures = {p["id"]: p for p in json.loads((BOARD / "pictures.json").read_text())["pictures"]}
    for name in TARGETS:
        tile(BOARD / pictures[name]["src"], OUT / f"target-{name}.png")
    for name in FRAMES:
        tile(ROOT / f"kit-scene/artifacts/dev/{name}.png", OUT / f"scene-{name}.png")


if __name__ == "__main__":
    main()
