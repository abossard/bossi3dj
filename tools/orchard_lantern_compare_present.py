"""Title and chapter a simultaneous Magic comparison while keeping its audio intact."""

import argparse
from html import escape
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

WIDTH, HEIGHT = 1920, 704
HEADER, FOOTER, PICTURE = 96, 68, 540
CAMERAS = ("Signature", "Bird’s-eye", "Isometric", "Low perspective")


def media_info(path):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-show_chapters", "-of", "json", str(path)]
    ))


def audio_hash(path):
    return subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0",
                                    "-c:a", "copy", "-f", "hash", "-hash", "sha256", "-"])


def timestamp(seconds):
    minutes, remainder = divmod(round(seconds), 60)
    return f"{minutes}:{remainder:02d}"


def labels(project, route, cuts, gsap):
    shutil.copyfile(gsap, project / "gsap.js")
    sections = []
    for state, camera in enumerate(CAMERAS):
        index = "".join(
            f'<li{" class=active" if i==state else ""}><time>{timestamp(t)}</time> {name}</li>'
            for i, (t, name) in enumerate(zip(cuts, CAMERAS, strict=True))
        )
        sections.append(f"""
<section class="clip" id="view-{state}" data-start="{state}" data-duration="1" data-track-index="1">
  <header>
    <div><span>EDITION VI · ORIGINAL</span><h1>{escape(route)}</h1></div>
    <div><span>EDITION VII · NEW</span><h1>{camera}</h1></div>
  </header>
  <footer><p>Gregor Tresher · <em>Goliath</em></p><ol>{index}</ol></footer>
</section>""")
    html = f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Lantern Run comparison labels</title>
<script src="gsap.js"></script>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#111617;color:#f5f3ed;font-family:system-ui,sans-serif}}
#root{{position:relative;width:100%;height:100%;overflow:hidden}}
.clip{{position:absolute;inset:0}}
header{{height:{HEADER}px;display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid #3a4343}}
header div{{display:flex;flex-direction:column;justify-content:center;padding:0 28px}}
header div+div{{border-left:1px solid #3a4343}}
span{{font-size:16px;letter-spacing:.13em;font-weight:650;color:#c0c8c6}}
h1{{margin:3px 0 0;font-size:34px;line-height:1.12;font-weight:650}}
footer{{position:absolute;bottom:0;height:{FOOTER}px;width:100%;display:flex;align-items:center;
        justify-content:space-between;border-top:1px solid #3a4343;padding:0 28px;font-size:21px}}
p{{margin:0}} ol{{display:flex;list-style:none;padding:0;margin:0;gap:29px}}
li{{color:#c0c8c6;white-space:nowrap}} time{{font-variant-numeric:tabular-nums;margin-right:4px}}
li.active{{color:white;text-decoration:underline;text-underline-offset:6px;font-weight:650}}
</style>
<div id="root" data-composition-id="labels" data-width="{WIDTH}" data-height="{HEIGHT}" data-start="0" data-duration="4">
{"".join(sections)}
</div>
<script>window.__timelines.labels = gsap.timeline({{paused:true}}).to({{}}, {{duration:4}});</script>
</html>
"""
    # The snapshot server may serve assembled HTML without a charset. Keep the
    # source ASCII and let the browser decode character references in the text.
    (project / "index.html").write_bytes(html.encode("ascii", errors="xmlcharrefreplace"))


def render_labels(project, cli):
    images = project / "snapshots"
    subprocess.run([*cli, "snapshot", str(project), "-o", str(images), "--at", ".5,1.5,2.5,3.5",
                    "--no-end", "--describe", "false", "--no-browser-gpu"], check=True)
    result = sorted(images.glob("*.png"))
    if len(result) != 4:
        raise RuntimeError(f"Expected four caption frames; found {len(result)}")
    return result


def mark_chapters(path, route, cuts, duration):
    safe_route = route.translate(str.maketrans({c: "\\"+c for c in "\\;#=\n"}))
    rows = [";FFMETADATA1", f"title=Lantern Run · {safe_route}"]
    for start, end, name in zip(cuts, (*cuts[1:], duration), CAMERAS, strict=True):
        rows.extend(("[CHAPTER]", "TIMEBASE=1/1000", f"START={round(start*1000)}",
                     f"END={round(end*1000)}", f"title={name}"))
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def compose(source, output, plates, cuts, duration, chapters):
    graph = [f"[0:v]crop={WIDTH}:{PICTURE}:0:270,pad={WIDTH}:{HEIGHT}:0:{HEADER}:color=0x111617[base]"]
    current = "base"
    for i, (start, end) in enumerate(zip(cuts, (*cuts[1:], duration), strict=True), 1):
        enabled = f"gte(t,{start:.6f})*lt(t,{end:.6f})"
        graph.append(f"[{i}:v]split[head{i}][foot{i}]")
        graph.append(f"[head{i}]crop={WIDTH}:{HEADER}:0:0[top{i}]")
        graph.append(f"[foot{i}]crop={WIDTH}:{FOOTER}:0:{HEIGHT-FOOTER}[bottom{i}]")
        graph.append(f"[{current}][top{i}]overlay=0:0:enable='{enabled}'[topdone{i}]")
        graph.append(f"[topdone{i}][bottom{i}]overlay=0:{HEIGHT-FOOTER}:enable='{enabled}'[done{i}]")
        current = f"done{i}"
    subprocess.run([
        "ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(source),
        *(item for plate in plates for item in ("-i", str(plate))), "-i", str(chapters),
        "-filter_complex_threads", "2", "-filter_complex", ";".join(graph),
        "-map", f"[{current}]", "-map", "0:a:0", "-map_chapters", str(len(plates)+1),
        "-map_metadata", f"{len(plates)+1}:g", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(output)
    ], check=True)


def run(source, output, route, cuts, cli, gsap):
    if output.exists():
        raise FileExistsError(output)
    info = media_info(source)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    if (video["width"], video["height"]) != (1920, 1080):
        raise ValueError("Expected the original Magic comparison with two 960×540 panels")
    duration = float(video.get("duration", info["format"]["duration"]))
    if any(a >= b for a, b in zip(cuts, (*cuts[1:], duration), strict=True)):
        raise ValueError("Camera switch times must be increasing and inside the take")
    with tempfile.TemporaryDirectory(prefix="orchard-compare-labels-") as folder:
        project = Path(folder)
        labels(project, route, cuts, gsap)
        plates = render_labels(project, cli)
        chapters = project / "chapters.ffmetadata"
        mark_chapters(chapters, route, cuts, duration)
        compose(source, output, plates, cuts, duration, chapters)
    result = media_info(output)
    video_out = next(s for s in result["streams"] if s["codec_type"] == "video")
    if ((video_out["width"], video_out["height"]) != (WIDTH, HEIGHT)
            or abs(float(video_out["duration"]) - duration) > .05
            or video_out.get("nb_frames") != video.get("nb_frames")
            or audio_hash(source) != audio_hash(output)
            or [c["tags"]["title"] for c in result["chapters"]] != list(CAMERAS)):
        raise RuntimeError("The comparison export lost frames, audio or chapters")
    print(output)


def observed_cuts(source):
    report = json.loads(source.with_name("validation.json").read_text())
    if report.get("film") != source.name or not report.get("passed"):
        raise ValueError("Use a passed capture or provide the three observed switch times explicitly")
    cues = report["camera_cues"]
    if len(cues) != len(CAMERAS):
        raise ValueError("Capture receipt must have one cue per camera")
    return tuple(float(row["observed"]) for row in cues[1:])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--route", default="Briar Causeway")
    parser.add_argument("--switches", nargs=3, type=float, help="Override the camera times in validation.json")
    parser.add_argument("--hyperframes", type=Path, help="Use a locally installed CLI entry point")
    parser.add_argument("--gsap", type=Path, required=True, help="Path to local GSAP browser bundle")
    args = parser.parse_args()
    runner = ["node", str(args.hyperframes)] if args.hyperframes else ["npx", "--no-install", "hyperframes"]
    os.environ.setdefault("PUPPETEER_EXECUTABLE_PATH", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    switches = args.switches if args.switches else observed_cuts(args.source)
    run(args.source, args.output, args.route, (0., *switches), runner, args.gsap)
