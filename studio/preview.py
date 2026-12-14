from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import signal
import subprocess
import sys

from .build import check_movie, replace_work, run, verify
from .projects import (LOCAL, ORCHARD, PROJECTS, ROBOT, ROOT, decks, digest, inside, mp, read,
                       render_inputs, robot_source, save, sha, snapshot, stamp)

REPLAY = "docs/port/osc/three_show__synthetic_sim.jsonl.gz"
PREVIEWS = LOCAL/"previews"
SAMPLE = "mocap_uppercut_jab__front"


def check_motion(path):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=64:36",
                                   "-f", "rawvideo", "-pix_fmt", "gray", "-"])
    size = 64 * 36
    frames = [raw[i:i+size] for i in range(0, len(raw), size)]
    lit = [sum(p > 18 for p in frame) for frame in frames]
    blank = [i for i, count in enumerate(lit) if count < 8]
    if blank:
        raise ValueError(f"{len(blank)} black frames. The first is frame {blank[0] + 1}.")
    samples = frames[::5]
    changes = [sum(abs(a-b) for a, b in zip(before, after)) / size for before, after in zip(samples, samples[1:])]
    moved = sum(d > 0.25 for d in changes)
    if moved < 2 and len(samples) >= 3:
        detail = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-vf",
                                          "select=not(mod(n\\,5)),scale=384:216", "-fps_mode", "passthrough",
                                          "-f", "rawvideo", "-pix_fmt", "gray", "-"])
        pixels = 384 * 216
        tiles = [detail[i:i+pixels] for i in range(0, len(detail), pixels)]
        moved = sum(sum(abs(a-b) > 24 for a,b in zip(x,y)) >= 80 for x,y in zip(tiles,tiles[1:]))
    if len(samples) < 3 or moved < 2:
        raise ValueError("Black or static picture. Check the source and render again.")
    print(f"{len(frames)} frames, no black frames, {moved} of {len(changes)} sample pairs changed", flush=True)
    return dict(frames=len(frames), samples=len(samples), changes=moved, lit=max(lit))


def scene_signature(show, scene):
    selected = {k: v for k, v in show["files"].items() if k.startswith(
        (f"Scenes/{scene}/", "Runtime/", "osc/"))}
    return digest([selected, stamp(ROOT/REPLAY)])


def record_scene(folder, scene, target):
    from tools import three_host
    host = folder/"Runtime/MacOS/three-host"
    server = "STUDIO_TEST_" + scene.upper()
    args = [host, "--scene", folder/"Scenes"/scene, "--syphon-name", server, "--osc-port", "19375",
            "--page-port", "19376", "--duration-s", "40", "--page-query", f"replay=/{REPLAY}&from=19"]
    with subprocess.Popen(args, cwd=ROOT) as proc:
        try:
            state = three_host._wait_slot_live(19376, 1, "ipc", pid=proc.pid, timeout_s=24)
            if state["host"]["pid"] != proc.pid or state["syphon_name"] != server:
                raise ValueError("The preview port is busy.")
            run("env", f"PYTHONPATH={mp.SYPHON_PATH}", mp.SYPHON_PYTHON, "tools/syphon_record.py",
                "--app", "three-host", "--server", server, "--seconds",
                "12", "--fps", "30", "--out", target, "--wall-clock", "--size", "1280x720", "--vflip",
                "--hardware-h264", "--hardware-bitrate", "14M")
        finally:
            if proc.poll() is None:
                proc.terminate()
    check_movie(target, 360, [1280, 720], 30)


def publish(base, source, signature, label, position, version):
    report = check_motion(source)
    poster = source.with_suffix(".jpg")
    run("ffmpeg", "-loglevel", "error", "-y", "-ss", position, "-i", source, "-frames:v", 1, "-q:v", 2, poster)
    if not poster.is_file():
        raise ValueError("Could not get a preview frame.")
    name = sha(source)[:20]
    base.mkdir(parents=True, exist_ok=True)
    source.replace(base/(name + ".mp4"))
    poster.replace(base/(name + ".jpg"))
    history = read(base/"history.json", [])
    item = dict(file=name, inputs=signature, name=label, version=version, **report)
    save(base/"history.json", [item] + [h for h in history if h["file"] != name][:1])
    for old in history[1:]:
        if old["file"] != name:
            for ext in (".mp4", ".jpg"):
                (base/(old["file"] + ext)).unlink(missing_ok=True)


def scenes(p, selected):
    folder = LOCAL/"build"/p["id"]
    show = verify(folder)
    if snapshot(p) != (show["sources"], []):
        raise ValueError("Rebuild the project before rendering a preview.")
    with TemporaryDirectory(dir=LOCAL) as tmp:
        for slot in decks(p):
            scene = slot["scene"]
            label = slot["label"]
            if selected and selected != scene:
                continue
            print(f"Recording {label} through Syphon", flush=True)
            source = Path(tmp)/(scene + ".mp4")
            record_scene(folder, scene, source)
            publish(PREVIEWS/scene, source, scene_signature(show, scene), label,
                    6.5 if scene == "swarm" else 5.5, show["version"])


def clip_by_id(name):
    clips = read(ROBOT/"manifest.json")["clips"]
    return next(c for c in clips if c["id"] == name)


def movie_sources(clip, plate):
    bd = read(ROBOT/"manifest.json")["backdrops"][plate]["angles"][clip["angle"]]
    return [robot_source(rel) for rel in (bd, clip["passes"]["shadow"], clip["passes"]["beauty"])]


def robot_signature(clip, plate):
    return digest([stamp(p) for p in movie_sources(clip, plate)] + [stamp(ROOT/"robot/vork/magic_composite.py")])


def robot_preview(clip, plate):
    from contextlib import ExitStack
    import numpy as np
    from robot.vork.magic_composite import composite_robot_magic

    label = clip["id"]
    before = robot_signature(clip, plate)
    width, height = 768, 432
    print(f"Compositing {label} with Backdrop {plate+1}", flush=True)
    with TemporaryDirectory(dir=LOCAL) as tmp:
        output = Path(tmp)/"preview.mp4"
        with ExitStack() as stack:
            streams = []
            for path, fmt in zip(movie_sources(clip, plate), ("rgb24", "gray", "rgba")):
                args = ["ffmpeg", "-v", "error", "-i", path, "-frames:v", str(clip["frames"]),
                        "-vf", f"scale={width}:{height}", "-pix_fmt", fmt, "-f", "rawvideo", "-"]
                streams.append(stack.enter_context(subprocess.Popen(args, stdout=subprocess.PIPE)))
            ff = ["ffmpeg", "-v", "error", "-f", "rawvideo", "-s", f"{width}x{height}", "-pix_fmt", "rgb24",
                  "-r", "30", "-i", "-", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "16", output]
            writer = stack.enter_context(subprocess.Popen(ff, stdin=subprocess.PIPE))
            for i in range(clip["frames"]):
                layers = []
                for reader, n in zip(streams, (3, 1, 4)):
                    buf = reader.stdout.read(width * height * n)
                    if len(buf) != width * height * n:
                        raise ValueError(f"Missing frame {i} of {label}")
                    layers.append(np.frombuffer(buf, dtype=np.uint8).reshape(height, width, n).astype(np.float32) / 255)
                frame = composite_robot_magic(*layers, fbo_8bit=True)
                writer.stdin.write((frame[:, :, :3] * 255).round().astype(np.uint8).tobytes())
        if any(s.returncode for s in streams + [writer]) or before != robot_signature(clip, plate):
            raise ValueError("The inputs changed or a decoder failed.")
        check_movie(output, clip["frames"], [width, height], 30)
        publish(PREVIEWS/label, output, before, f"Backdrop {plate+1}", clip["frames"]/60, before[:12])


def missing_previews():
    clips = read(ROBOT/"manifest.json")["clips"]
    failed = []
    for i, clip in enumerate(clips, 1):
        name = clip["id"]
        try:
            base = PREVIEWS/name
            previous = read(base/"history.json", [])
            if previous:
                last = previous[0]
                movie = base/(last["file"]+".mp4")
                if (movie.is_file() and movie.with_suffix(".jpg").is_file() and sha(movie).startswith(last["file"])
                        and robot_signature(clip, int(last["name"][-1])-1) == last["inputs"]):
                    continue
            print(f"Clip {i} of {len(clips)}", flush=True)
            robot_preview(clip, 0)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f"{name}: {exc}", flush=True)
            failed.append(name)
    if failed:
        raise ValueError("Failed previews: " + ", ".join(failed))
    print(f"{len(clips)} Clip previews checked")


def render(clip, plate):
    name = clip["id"]
    if clip["angle"] not in ("front", "side"):
        raise ValueError("The vork renderer only supports solo Moves.")
    if shutil.disk_usage(LOCAL).free < 6 * 1024**3:
        raise ValueError("Free 6 GB of working space for the EXR frames and Passes.")
    before = render_inputs(clip)
    render_dir = LOCAL/"renders"
    render_dir.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=render_dir) as tmp:
        out = Path(tmp)/"package"
        save(out/"manifest.json", read(ROBOT/"manifest.json"))
        print(f"Rendering {name} in vork. {clip['frames']} frames at 64 samples.", flush=True)
        run(ROOT/".venv/bin/python", "-m", "robot.vork.render_clips", name, "--force",
            "--package", out, "--probe", Path(tmp)/"probe")
        if render_inputs(clip) != before:
            raise ValueError("The render inputs changed. The previous Clip stays in use.")
        for rel in clip["passes"].values():
            check_movie(inside(out, rel), clip["frames"], [1920, 1080], 30)
        save(out/"render.json", dict(inputs=before))
        replace_work(out, render_dir/name)
    robot_preview(clip, plate)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("Render stopped."))
    action, project, selected, plate = sys.argv[1:]
    p = PROJECTS[project]
    if p["group"] == "three" and action == "preview":
        if selected not in ["", *(s["scene"] for s in decks(p))]:
            raise ValueError("Unknown scene")
        scenes(p, selected)
    elif project == "robot" and action == "preview" and selected == "all":
        missing_previews()
    elif project == "robot":
        clip = clip_by_id(selected)
        if action == "render":
            render(clip, int(plate))
        elif action == "preview":
            robot_preview(clip, int(plate))
    elif project.startswith("orchard7") and action == "preview":
        row = next(r for r in read(ROOT/ORCHARD/"manifest.json") if r["id"] == selected)
        with TemporaryDirectory(dir=LOCAL) as tmp:
            run(ROOT/".venv/bin/python", "tools/orchard_lantern_previews.py", "--out", tmp,
                "--scene", row["title"], "--force")
            shot = read(Path(tmp)/"manifest.json")[0]
            view = shot["views"][shot["featured"]]
            publish(PREVIEWS/selected, Path(tmp)/view["film"], digest(view["assets"]),
                    shot["title"], 0.5, digest(view["assets"])[:12])
