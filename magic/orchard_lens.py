"""Compile the source-space lens into self-contained ISF modules for Magic.

The compositor receives finished pixels. A wider view must be evaluated in the
generator, before tracing a ray, selecting a procedural cell or projecting a light.
"""
import json
from pathlib import Path
import re
import shutil


PINS = {"lensZoom": "Zoom", "lensX": "CenterX", "lensY": "CenterY", "lensRoll": "Rotation"}

LENS = """
// Performer lens, applied before scene geometry and material evaluation.
vec2 orchardLensUV() {
    vec2 aspect = vec2(RENDERSIZE.x / RENDERSIZE.y, 1.0);
    vec2 film = (gl_FragCoord.xy / RENDERSIZE - 0.5) * aspect;
    float a = (lensRoll - 0.5) * 6.283185307;
    film = mat2(cos(a), sin(a), -sin(a), cos(a)) * film;
    return 0.5 + film * exp2((0.5-lensZoom)*2.4) / aspect + (vec2(lensX,lensY)-0.5)*0.84;
}
vec4 orchardLensPixel() {
    return vec4(orchardLensUV() * RENDERSIZE, gl_FragCoord.zw);
}
"""


def compile_lens(source: Path, directory: Path) -> Path:
    """Preserve source credits and image imports. No modification of historical ISFs."""
    directory.mkdir(exist_ok=True, parents=True)
    header, body = source.read_text().split("*/", 1)
    meta = json.loads(header.strip()[2:])
    meta["INPUTS"].extend({"NAME": key, "TYPE": "float", "DEFAULT": 0.5,
                           "MIN": 0, "MAX": 1} for key in PINS)
    for image in meta.get("IMPORTED", {}).values():
        src = source.parent / image["PATH"]
        name = source.stem + "-" + src.name
        dest = directory / name
        if not dest.exists() or dest.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dest)
        image["PATH"] = name
    body, count = re.subn(r"\b(gl_FragCoord|isf_FragNormCoord)\b",
                          lambda m: "orchardLensPixel()" if m[0] == "gl_FragCoord" else "orchardLensUV()", body)
    if not count:
        raise ValueError(f"{source} has no film coordinates")
    dest = directory / (source.stem + "Lens.fs")
    code = "/*" + json.dumps(meta, indent=1) + "*/\n" + LENS + body
    if not dest.exists() or dest.read_text() != code:
        dest.write_text(code)
    return dest
