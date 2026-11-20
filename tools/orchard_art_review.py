"""Render Night Orchard ISFs in an isolated Apple software OpenGL framebuffer.

    .venv/bin/python tools/orchard_art_review.py magic/showcase/shaders/PalmPress.fs \
        --finish magic/showcase/shaders/OrchardPrint.fs --out /tmp/orchard-art --motion
    .venv/bin/python tools/orchard_art_review.py --out /tmp/night-orchard-ii-full \
        --look-sheet magic/showcase/edition2/looks.jpg

The five stills share a fixed clock and audio state. The optional motion study walks
Opposite through its range with procedural audio envelopes, all in the CPU renderer.
"""
import argparse
from collections.abc import Mapping
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
HEADER = re.compile(r"^\s*/\*(.*?)\*/", re.DOTALL)
ISF_PREFIX = """#version 120
uniform vec2 RENDERSIZE;
uniform float TIME;
#define isf_FragNormCoord (gl_FragCoord.xy / RENDERSIZE)
#define IMG_NORM_PIXEL(tex, uv) texture2D(tex, uv)
"""


def fragment(path, textures=None, load_image=None):
    """Expand the scalar generator and one-image finish subset used by the show."""
    source = Path(path).read_text()
    match = HEADER.match(source)
    if not match:
        raise ValueError(f"{path}: expected ISF header")
    meta = json.loads(match[1])
    if meta.get("PASSES"):
        raise ValueError(f"{path}: this renderer supports single-pass ISFs")
    declarations = []
    if meta.get("IMPORTED"):
        if textures is None or load_image is None:
            raise ValueError(f"{path}: rendering imported samplers requires texture bindings")
        for name, spec in meta["IMPORTED"].items():
            if not re.fullmatch(r"[A-Za-z_]\w*", name):
                raise ValueError(f"Invalid imported sampler {name!r}")
            image = load_image(Path(path).parent / spec["PATH"])
            textures[name] = image
            declarations.extend([f"uniform sampler2D {name};",
                                 f"#define {name}_size vec2({image['width']}.0,{image['height']}.0)"])
    defaults = {"TIME": 0.0}
    for item in meta["INPUTS"]:
        name, kind = item["NAME"], item["TYPE"]
        if kind == "float":
            declarations.append(f"uniform float {name};")
            defaults[name] = item.get("DEFAULT", 0)
        elif kind == "image" and name == "inputImage":
            declarations.append("uniform sampler2D inputImage;")
        else:
            raise ValueError(f"{path}: unsupported input {name} ({kind})")
    body = source[match.end():]
    for name in ["inputImage", *meta.get("IMPORTED", {})]:
        size_name = "RENDERSIZE" if name == "inputImage" else name + "_size"
        body = re.sub(r"\bIMG_SIZE\s*\(\s*" + name + r"\s*\)", size_name, body)
        pattern = r"\bIMG_PIXEL\s*\(\s*" + name + r"\s*,"
        if re.search(pattern, body):
            declarations.append(f"vec4 {name}_atPixel(vec2 p) {{ return texture2D({name},p/{size_name}); }}")
            body = re.sub(pattern, name + "_atPixel(", body)
    return ISF_PREFIX + "\n".join(declarations) + "\n" + body, defaults, hashlib.sha256(source.encode()).hexdigest()


def values(defaults, overrides):
    unknown = overrides.keys() - defaults.keys()
    if unknown:
        raise ValueError(f"Unknown uniforms: {', '.join(sorted(unknown))}")
    result = {key: float(v) for key, v in {**defaults, **overrides}.items()}
    if not all(math.isfinite(v) for v in result.values()):
        raise ValueError("Non-finite uniform")
    return result


class OffscreenRenderer:
    """Compile the small macOS renderer once. render() returns RGB frames in top-down row order."""

    def __init__(self, *, accelerated=False):
        self.accelerated = accelerated
        self.temp = tempfile.TemporaryDirectory(prefix="orchard-render-")
        self.binary = Path(self.temp.name) / "orchard-offscreen"
        subprocess.run(["cc", "-fobjc-arc", "-framework", "Foundation", "-framework", "OpenGL",
                        str(HERE / "orchard_offscreen.m"), "-o", str(self.binary)], check=True)
        self.renderer_name = ""
        self.images = {}

    def load_image(self, path):
        # Large layered plates cost hundreds of megabytes when expanded. Decode
        # once per edit, then memory-map the raw file on each CGL invocation.
        path = path.resolve()
        stat = path.stat()
        fingerprint = (path, stat.st_mtime_ns, stat.st_size)
        if fingerprint not in self.images:
            raw = Path(self.temp.name) / f"sampler-{len(self.images)}.rgba"
            with Image.open(path) as source:
                rgba = source.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                raw.write_bytes(rgba.tobytes())
            self.images[fingerprint] = {"width": rgba.width, "height": rgba.height, "path": str(raw)}
        return self.images[fingerprint]

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.temp.cleanup()

    def write_rgba(self, shader, frames, *, size=(480, 270), finish=None, finish_values=None, output=None):
        """Write bottom-up RGBA to an open binary file or pipe. Omitting output returns bytes."""
        w, h = size
        if w < 1 or h < 1 or not frames:
            raise ValueError("At least one frame and a positive canvas size are required")
        scene_images = {}
        generator, defaults, self.shader_sha256 = fragment(shader, scene_images, self.load_image)
        self.finish_sha256 = None
        job = {"width": w, "height": h, "generator": generator, "accelerated": self.accelerated,
               "frames": [values(defaults, frame) for frame in frames], "generatorImages": scene_images}
        if finish is not None:
            job["finishImages"] = {}
            job["finish"], post_defaults, self.finish_sha256 = fragment(finish, job["finishImages"], self.load_image)
            if finish_values is None or isinstance(finish_values, Mapping):
                job["finishValues"] = values(post_defaults, finish_values or {})
            else:
                job["finishFrames"] = [values(post_defaults, controls) for controls in finish_values]
                if len(job["finishFrames"]) != len(job["frames"]):
                    raise ValueError("One set of finish controls is required per frame")
        elif finish_values:
            raise ValueError("Finish controls require a finish shader")
        run = subprocess.run([str(self.binary)], input=json.dumps(job).encode(), stderr=subprocess.PIPE,
                             stdout=output if output is not None else subprocess.PIPE)
        if run.returncode:
            raise RuntimeError(f"{shader}: " + run.stderr.decode(errors="replace"))
        self.renderer_name = run.stderr.decode().strip()
        return run.stdout

    def render(self, shader, frames, *, size=(480, 270), finish=None, finish_values=None):
        """Return upright RGB frames. Finish values can be shared or supplied for each frame."""
        w, h = size
        data = self.write_rgba(shader, frames, size=size, finish=finish, finish_values=finish_values)
        rgba = np.frombuffer(data, dtype=np.uint8).reshape(len(frames), h, w, 4)
        return np.ascontiguousarray(rgba[:, ::-1, :, :3])


def controls(seconds, face):
    """Deterministic parameter fixture. All stills use the same six envelopes."""
    beat = seconds * 2
    return {"motionClock": seconds, "TIME": seconds, "opposite": face, "detail": 0.55, "shape": 0.5,
            "bass": 0.42 + 0.21 * math.sin(beat * math.pi),
            "kick": 0.80 * math.exp(-5 * (beat % 1)),
            "snare": 0.68 * math.exp(-6 * ((beat + 1) % 2)),
            "hats": 0.70 * math.exp(-4 * ((beat * 2) % 1)),
            "energy": 0.58, "width": 0.47}


def measure(rgb):
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722])
    return {"mean_luma": round(float(luma.mean()), 2),
            "p95_minus_p05": round(float(np.quantile(luma, .95) - np.quantile(luma, .05)), 2),
            "lit_share": round(float((luma > 8).mean()), 4),
            "white_share": round(float((luma > 246).mean()), 4)}


def family_sheet(study_dir, stem, faces):
    """A review strip from completed stills, available while a longer motion study runs."""
    strip = Image.new("RGB", (480 * len(faces), 300), "#121319")
    draw = ImageDraw.Draw(strip)
    for i, face in enumerate(faces):
        with Image.open(study_dir / f"{stem}-{i}.png") as image:
            strip.paste(image, (i * 480, 0))
        draw.text((i * 480 + 10, 276), f"{stem}   {face:g}", fill="#EEEEEF")
    path = study_dir / (stem + "-sheet.jpg")
    strip.save(path, quality=94)
    return path


def endpoint_sheet(study_dir, destination, faces=None):
    """Publish Edition II's eight labeled looks from the actual rendered endpoints."""
    if faces is None:
        faces = json.loads((study_dir / "report.json").read_text())["opposite"]
    endpoints = [faces.index(0), faces.index(1)]
    release = "PelagicTides" if (study_dir / f"PelagicTides-{endpoints[0]}.png").is_file() else "ReleaseTides"
    rows = (("HeliconiaCut", "Heliconia", "Cutting Room"), ("QuarryHall", "Sluice Hall", "Black Quarry"),
            ("TorsionPress", "Torsion", "Strike Press"), (release, "Tidal Glass", "Night Bloom"))
    face_width, face_height = 480, 270
    margin, gutter, caption = 12, 8, 43
    canvas = Image.new("RGB", (2 * margin + face_width * 2 + gutter, margin + 4 * (face_height + caption)), "#101119")
    draw = ImageDraw.Draw(canvas)
    font_path = Path("/Library/Fonts/WorkSans-Medium.ttf")
    font = ImageFont.truetype(str(font_path), 23) if font_path.exists() else ImageFont.load_default(size=23)
    for row, (stem, *names) in enumerate(rows):
        for column, (index, name) in enumerate(zip(endpoints, names)):
            x = margin + column * (face_width + gutter)
            y = margin + row * (face_height + caption)
            with Image.open(study_dir / f"{stem}-{index}.png") as original:
                canvas.paste(original.resize((face_width, face_height), Image.Resampling.LANCZOS), (x, y))
            draw.text((x + 2, y + face_height + 6), name, font=font, fill="#F0EEE6")
    destination.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(destination, quality=94)
    return destination


def study(args):
    faces = args.opposites
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (480 * len(faces), 300 * len(args.shaders)), "#121319")
    ink = ImageDraw.Draw(sheet)
    report = {"clock": args.clock, "opposite": faces, "finish": str(args.finish), "shaders": {}}
    with OffscreenRenderer(accelerated=args.accelerated) as renderer:
        for row, shader in enumerate(args.shaders):
            stills = renderer.render(shader, [controls(args.clock, face) for face in faces], finish=args.finish)
            stats = []
            for col, (face, rgb) in enumerate(zip(faces, stills)):
                frame = Image.fromarray(rgb)
                frame.save(out / f"{shader.stem}-{col}.png")
                sheet.paste(frame, (col * 480, row * 300))
                ink.text((col * 480 + 10, row * 300 + 276), f"{shader.stem}   {face:g}", fill="#EEEEEF")
                frame_stats = measure(rgb)
                if col:
                    frame_stats["rgb_change_from_previous_face"] = round(float(
                        np.abs(rgb.astype(float) - stills[col-1]).mean()), 2)
                stats.append(frame_stats)
            report["shaders"][shader.stem] = {"stills": stats, "sha256": renderer.shader_sha256}
            report["finish_sha256"] = renderer.finish_sha256
            if args.motion:
                count, rate = 24, 8
                keys = [controls(args.clock + i / rate, i / (count - 1)) for i in range(count)]
                sequence = renderer.render(shader, keys, size=(320, 180), finish=args.finish)
                if renderer.shader_sha256 != report["shaders"][shader.stem]["sha256"] or renderer.finish_sha256 != report["finish_sha256"]:
                    raise RuntimeError(f"{shader}: shader sources changed during the study")
                variation = np.abs(np.diff(sequence.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))
                report["shaders"][shader.stem]["motion"] = {
                    "sample_count": count, "seconds": count / rate,
                    "mean_frame_delta": round(float(variation.mean()), 2),
                    "max_frame_delta": round(float(variation.max()), 2)}
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", "320x180", "-framerate", str(rate), "-i", "-", "-an", "-c:v", "libx264",
                                "-crf", "17", "-pix_fmt", "yuv420p", str(out / f"{shader.stem}.mp4")],
                               input=sequence.tobytes(), check=True)
        report["renderer"] = renderer.renderer_name
    sheet.save(out / "sheet.jpg", quality=94)
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(out / "report.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("shaders", type=Path, nargs="*")
    p.add_argument("--finish", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--look-sheet", type=Path, help="compose Edition II's eight labeled endpoints from --out")
    p.add_argument("--motion", action="store_true")
    p.add_argument("--accelerated", action="store_true", help="use a windowless hardware OpenGL framebuffer")
    p.add_argument("--clock", type=float, default=6.22)
    p.add_argument("--opposites", type=float, nargs="+", default=[0, .25, .5, .75, 1])
    args = p.parse_args()
    if not args.shaders and not args.look_sheet:
        p.error("Specifying shaders or --look-sheet is required")
    if args.shaders:
        study(args)
    if args.look_sheet:
        print(endpoint_sheet(args.out, args.look_sheet))
