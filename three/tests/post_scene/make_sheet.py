"""Assemble 480x270 labeled 4x-magnified comparison tiles into three/tests/post_scene/sheet.png."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

TW, TH = 480, 270
COLS = 6


def build_sheet(manifest_path: Path, out_path: Path) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    tiles = manifest["tiles"]
    if len(tiles) > 36:
        raise SystemExit(f"too many tiles: {len(tiles)} > 36")

    rows = (len(tiles) + COLS - 1) // COLS
    sheet = Image.new("RGB", (TW * COLS, TH * rows), (0, 0, 0))
    draw = ImageDraw.Draw(sheet)

    for idx, entry in enumerate(tiles):
        col = idx % COLS
        row = idx // COLS
        x0 = col * TW
        y0 = row * TH

        img = Image.open(entry["path"]).convert("RGB")
        # Exact 4x nearest-neighbor magnification of the 120x68 ROI, or fit into 480x270.
        if entry.get("crop"):
            cx, cy, cw, ch = entry["crop"]
            img = img.crop((cx, cy, cx + cw, cy + ch))
        tile = img.resize((TW, TH), Image.NEAREST)

        boost = float(entry.get("boost", 1.0))
        if boost > 1.0:
            # Linear-factor boost in sRGB space so dark quantization bands and black-floor speckles are unmistakable.
            lut = [min(255, int(round(i * boost))) for i in range(256)]
            tile = tile.point(lut * 3)

        sheet.paste(tile, (x0, y0))
        # Thin border + high-contrast label bar at top-left.
        draw.rectangle([x0, y0, x0 + TW - 1, y0 + TH - 1], outline=(48, 48, 48))
        label = entry["label"]
        draw.rectangle([x0 + 2, y0 + 2, x0 + 2 + len(label) * 7 + 10, y0 + 18], fill=(0, 0, 0))
        draw.text((x0 + 7, y0 + 5), label, fill=(255, 240, 80))

    sheet.save(out_path)
    print(f"wrote {out_path} ({TW * COLS}x{TH * rows}, {len(tiles)} tiles)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: make_sheet.py <manifest.json> <out.png>")
    build_sheet(Path(sys.argv[1]), Path(sys.argv[2]))
