"""Contact sheets of rendered package Clips for the shot-reviewer: each frame composited the way robot.magic draws it
(robot/vork/magic_composite.py: Backdrop plate, Shadow Pass multiplied, beauty through Mask), on a plate, with the
drop-tier effect chain, and on plain black and white. 480 px tiles, at most 36 per sheet; one sheet of 1:1 crops.

    .venv/bin/python robot/build/review/vork_sheets.py --package robot/package/v1 --out robot/build/probe/vork/sheets \\
        mocap_uppercut_jab__front mocap_uppercut_jab__side
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from robot.vork import encode, magic_composite as mc  # noqa: E402

W, H, TILE = 1920, 1080, 480
CROP = 480


def frames(path, pix_fmt, channels, picks):
    """Decoded frames `picks` of a movie as float32 0..1, shape (H, W, channels)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", pix_fmt, "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, channels)
    return {f: a[f].astype(np.float32) / 255.0 for f in picks}


def label(img, text):
    ImageDraw.Draw(img).text((6, 4), text, fill=(255, 255, 0))
    return img


def tile(rgb, text):
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((TILE, TILE * H // W), Image.LANCZOS)
    return label(im, text)


def sheet(tiles, path, cols=4):
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (cols * w, rows * h))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * w, (i // cols) * h))
    out.save(path, quality=92)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--package", default="robot/package/v1")
    ap.add_argument("--out", default="robot/build/probe/vork/sheets")
    ap.add_argument("--backdrop", default="greeble_01")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    man = {c["id"]: c for c in json.load(open(os.path.join(a.package, "manifest.json")))["clips"]}
    made = []
    for cid in a.clips:
        c = man[cid]
        hits = [h["f"] for h in json.load(open(os.path.join(a.package, c["clip_data"])))["hits"]]
        picks = sorted({0, c["frames"] - 1, *hits})[:9]      # 4 tiles each, 36 per sheet
        picks += [f for f in encode.select_sheet_frames(c["frames"], hits, even_steps=4) if f not in picks][:9 - len(picks)]
        picks.sort()
        beauty = frames(os.path.join(a.package, c["passes"]["beauty"]), "rgba", 4, picks)
        shadow = frames(os.path.join(a.package, c["passes"]["shadow"]), "gray", 1, picks)
        plate_path = os.path.join(a.package, "backdrop", a.backdrop, c["angle"] + ".mov")
        plate = frames(plate_path, "rgb24", 3, [0])[0]
        black, white = np.zeros((H, W, 3), np.float32), np.ones((H, W, 3), np.float32)
        tiles = []
        for f in picks:
            kind = "hit" if f in hits else "f"
            on_plate = mc.composite_robot_magic(plate, shadow[f][..., 0], beauty[f])
            tiles += [tile(on_plate[..., :3], f"{cid} {kind} {f} plate"),
                      tile(mc.apply_effect_chain(on_plate, "drop_grade")[..., :3], f"{f} drop grade"),
                      tile(mc.composite_robot_magic(black, np.ones((H, W)), beauty[f])[..., :3], f"{f} black"),
                      tile(mc.composite_robot_magic(white, shadow[f][..., 0], beauty[f])[..., :3], f"{f} white")]
        made.append(sheet(tiles[:36], os.path.join(a.out, cid + ".jpg")))
        crops = []
        f = max([h for h in hits if h in picks], default=picks[len(picks) // 2])
        on_plate = mc.composite_robot_magic(plate, shadow[f][..., 0], beauty[f])
        ys, xs = np.nonzero(beauty[f][..., 3] > 0.5)
        head = (int(ys.min()), int(np.median(xs)))
        feet = (int(ys.max()), int(np.median(xs)))
        for name, (y, x), base in (("head", head, on_plate[..., :3]), ("feet and shadow", feet, on_plate[..., :3]),
                                   ("edge on white", head, mc.composite_robot_magic(white, np.ones((H, W)), beauty[f])[..., :3]),
                                   ("edge on black", feet, mc.composite_robot_magic(black, np.ones((H, W)), beauty[f])[..., :3])):
            y0 = min(max(0, y - CROP // 4), H - CROP)
            x0 = min(max(0, x - CROP // 2), W - CROP)
            im = Image.fromarray((np.clip(base[y0:y0 + CROP, x0:x0 + CROP], 0, 1) * 255 + 0.5).astype(np.uint8))
            crops.append(label(im, f"{cid} {f} {name} 1:1"))
        made.append(sheet(crops, os.path.join(a.out, cid + "__crops.jpg"), cols=2))
    print("\n".join(made))


if __name__ == "__main__":
    main()
