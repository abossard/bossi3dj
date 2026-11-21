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


# Keep the surveyed 18% road camera and the close-up end stop. Between
# them the neutral desk position frames the full vehicle, including its cab.
FREIGHT_FRAMING = """
float freightZoomSegment(float lo,float hi,float u,float span,float startSlope,float endSlope) {
    return mix(lo,hi,u*u*(3.0-2.0*u)) + span*u*(1.0-u)*((1.0-u)*startSlope-u*endSlope);
}
float freightLensZoom(float z) {
    if(z<=0.18) return z;
    if(z<0.50) return freightZoomSegment(0.18,0.29,(z-0.18)/0.32,0.32,1.0,0.34);
    return freightZoomSegment(0.29,1.0,(z-0.50)/0.50,0.50,0.34,1.0);
}
// The camera looks across the road on A. Give its approaching nose room at
// neutral while preserving both the surveyed wide lens and the close-up end.
float freightHorizontalCenter() {
    float neutral = smoothstep(0.18,0.49,lensZoom)*(1.0-smoothstep(0.51,0.94,lensZoom));
    float crossing = 1.0-smoothstep(0.02,0.92,opposite);
    return lensX-0.19*neutral*crossing;
}
// Only the shared lens below reads this handle; the actual horizontal knob
// is read directly above and retains its full continuous range.
#define lensX freightHorizontalCenter()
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
    optics = LENS
    if source.stem == "DuneFreight":
        optics = FREIGHT_FRAMING + LENS.replace("0.5-lensZoom", "0.5-freightLensZoom(lensZoom)")
    if "ORCHARD_BOUNDED_PLATE_LENS" in body:
        optics = "#define ORCHARD_BOUNDED_PLATE_LENS 1\n" + optics
    code = "/*" + json.dumps(meta, indent=1) + "*/\n" + optics + body
    if not dest.exists() or dest.read_text() != code:
        dest.write_text(code)
    return dest
