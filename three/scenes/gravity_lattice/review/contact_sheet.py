"""Tile frames into a contact sheet of 480 px wide tiles, row by row.

    .venv/bin/python three/scenes/colossus/review/contact_sheet.py OUT.png COLS IMG [IMG ...]
"""
import sys

from PIL import Image

TILE_W = 480


def sheet(paths, cols):
    tiles = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        tiles.append(im.resize((TILE_W, round(im.height * TILE_W / im.width)), Image.LANCZOS))
    tile_h = max(t.height for t in tiles)
    rows = -(-len(tiles) // cols)
    out = Image.new("RGB", (cols * TILE_W, rows * tile_h))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * TILE_W, (i // cols) * tile_h))
    return out


if __name__ == "__main__":
    sheet(sys.argv[3:], int(sys.argv[2])).save(sys.argv[1])
