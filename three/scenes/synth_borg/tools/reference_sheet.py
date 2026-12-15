"""Contact sheets for the shot-reviewer.

    .venv/bin/python three/scenes/synth_borg/tools/reference_sheet.py OUTDIR             one sheet for each height band and kind
    .venv/bin/python three/scenes/synth_borg/tools/reference_sheet.py OUTDIR PICTURE...  sheets of 12 of the given pictures
    .venv/bin/python three/scenes/synth_borg/tools/reference_sheet.py --small OUTDIR PICTURE...  sheets of 24 in 320x180 tiles (triage of the film pool)

Each picture fits into a numbered 480x320 tile, aspect kept; OUTDIR/<sheet>.txt lists the numbers with the file paths.
"""
import pathlib
import sys

from PIL import Image, ImageDraw

import reference_stats as stats


def sheet(files, path, w=480, h=320, columns=3):
    image = Image.new("RGB", (w * columns, h * ((len(files) + columns - 1) // columns)))
    for i, file in enumerate(files):
        tile = stats.load(file)
        tile.thumbnail((w, h))
        ImageDraw.Draw(tile).text((8, 8), str(i + 1), fill=(255, 255, 0))
        image.paste(tile, (w * (i % columns), h * (i // columns)))
    image.save(path.with_suffix(".png"))
    path.with_suffix(".txt").write_text("\n".join(f"{i + 1} {f}" for i, f in enumerate(files)) + "\n")


args = sys.argv[1:]
small = args[0] == "--small"
args = args[small:]
out = pathlib.Path(args[0])
out.mkdir(parents=True, exist_ok=True)
if args[1:]:
    files = [pathlib.Path(p) for p in args[1:]]
    count = 24 if small else 12
    for start in range(0, len(files), count):
        sheet(files[start:start + count], out / f"sheet-{start // count + 1:02d}", *((320, 180, 4) if small else ()))
else:
    found = stats.bands()
    for band in stats.BANDS[:4]:
        for kind in stats.KINDS:
            files = [p for p, b in found.items() if b["band"] == band and b["kind"] == kind]
            if files:
                sheet(files, out / f"{band}-{kind}".replace(" ", "_"))
