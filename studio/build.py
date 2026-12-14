from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import platform
import plistlib
import re
import shutil
import subprocess
import sys

from .projects import (ARCHIVE, BLENDER, BORG_BLEND, LOCAL, MAGIC, PROJECTS, ROBOT, ROOT, SLOTS, THREE,
                       borg_files, decks, digest, files, inside, mp, read, robot_source, save, sha, shader_files,
                       shader_path, shader_project, snapshot, sources, stamp)

APP = "Start Show.app"
LAUNCHER = APP + "/Contents/MacOS/Start Show"


def run(*args, cwd=ROOT):
    subprocess.run(list(map(str, args)), check=True, cwd=cwd)


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.stat().st_size > 1024 * 1024 and sys.platform == "darwin":
        run("/bin/cp", "-c", src, dest)
    else:
        shutil.copy2(src, dest)


def stage_host(p, out, work):
    print("Building the scene host", flush=True)
    host = THREE/"host"
    if not (THREE/"scenes/proof/dist/index.html").is_file():
        run("node", THREE/"scenes/proof/build.mjs")
    cargo = ["cargo", "build", "--manifest-path", host/"Cargo.toml", "--release", "--locked", "--offline"]
    cache = ROOT/"studio/local/cargo"
    if (cache/"registry").is_dir():
        subprocess.run(cargo, cwd="/", env=dict(os.environ, CARGO_HOME=str(cache), RUSTUP_TOOLCHAIN="stable"), check=True)
    else:
        run(*cargo)
    exe = out/"Runtime/MacOS/three-host"
    copy(host/"target/release/three-host", exe)
    framework = host/"frameworks"
    lib = "Syphon.framework"
    shutil.copytree(framework/lib, out/"Runtime/Frameworks"/lib)
    copy(framework/(lib + ".LICENSE"), out/"Runtime"/(lib + ".LICENSE"))
    run("install_name_tool", "-delete_rpath", framework, exe)
    run("codesign", "--force", "--sign", "-", exe)
    run("codesign", "--verify", "--strict", exe)
    load = subprocess.check_output(["otool", "-l", exe], text=True)
    if re.findall(r"cmd LC_RPATH\s+cmdsize \d+\s+path (.*?) \(offset", load) != ["@executable_path/../Frameworks"]:
        raise ValueError("The host still needs a framework from the checkout.")
    copy(ROOT/"osc/contract.json", out/"osc/contract.json")
    copy(THREE/"node_modules/three/LICENSE", out/"Runtime/three.LICENSE")
    slots = []
    for i, slot in enumerate(decks(p)):
        scene = slot["scene"]
        print(f"Building {slot['label']}", flush=True)
        base = work/scene
        for source in (THREE/"scenes"/scene).glob("*.js"):
            copy(source, base/source.name)
        run("node", THREE/"kit/build.mjs", base)
        folder = out/"Scenes"/scene
        folder.parent.mkdir(exist_ok=True)
        (base/"dist").rename(folder)
        for rel in ("index.html", "kit/rows.js", "scene/scene.js", "vendor/three.webgpu.js"):
            if not (folder/rel).is_file():
                raise ValueError(f"{scene} has no {rel}")
        slots.append(f"{slot['name']}=Scenes/{scene},{slot['syphon_name']},{9210 + i}")
    return slots


def blender_command():
    status = json.loads(subprocess.check_output([sys.executable, ROOT/"tools/blender_lock.py", "status"]))
    if status["blender"] or (status["lock"] and not status["expired"]):
        raise ValueError("Blender is in use. Retry when it is free.")
    if subprocess.run(["pgrep", "-f", "Godot_mono.app/Contents/MacOS/Godot"], stdout=subprocess.DEVNULL).returncode == 0:
        raise ValueError("Godot is running. Wait for the GPU to be free.")
    return [os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender"),
            "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1"]


def check_blend(path):
    output = subprocess.check_output([*blender_command(), path, "--python", ROOT/"tools/blend_paths.py"], text=True)
    result = next((line[12:] for line in output.splitlines() if line.startswith("BLEND_PATHS ")), "")
    if not result:
        raise ValueError("Blender did not report external paths.")
    refs = json.loads(result)["rows"]
    for row in refs:
        rel = row["path"]
        if not rel.startswith("//") or not row["exists"] or not inside(path.parent, rel[2:]).is_file():
            raise ValueError(f"Missing or nonportable Blender file: {rel}")
    print(f"{path.name}: checked {len(refs)} external paths", flush=True)
    return {inside(path.parent, r["path"][2:]) for r in refs}


def borg_authoring(rows):
    try:
        folder = inside(LOCAL, "borg/authoring")
        scene = inside(folder, "synth_borg.blend")
        receipt = read(inside(folder, "scene.json"))
        if not isinstance(receipt, dict) or not scene.is_file():
            return None
        expected = dict(inputs=digest(rows), sha256=stamp(scene), external=[])
        if receipt == expected:
            return scene, expected["sha256"]
    except (OSError, ValueError):
        pass


def stage_blender(p, out, rows=None, authoring_only=False):
    base = out/"blender/scenes"
    if p["id"] == "borg":
        meter = out/"Runtime/MacOS/borg-meter"
        meter.parent.mkdir(parents=True, exist_ok=True)
        run("swiftc", "-O", ROOT/"studio/BorgMeter.swift", "-o", meter)
        run("codesign", "--force", "--sign", "-", meter)
        for source in borg_files():
            copy(source, out/source.relative_to(ROOT))
        scene = out/BORG_BLEND
        authoring = borg_authoring(rows if rows is not None else snapshot(p)[0])
        if authoring:
            print("Staging the verified SYNTH-BORG scene", flush=True)
            source, expected = authoring
            copy(source, scene)
            if stamp(scene) != expected:
                raise ValueError("The authoring scene changed during the copy.")
        else:
            if authoring_only:
                raise ValueError("The reviewed authoring scene changed. Refresh its receipt or rebuild.")
            print("Building SYNTH-BORG from factory startup", flush=True)
            run(*blender_command(), "--python", base/"synth_borg/build.py", "--", "--out", scene,
                cwd=base/"synth_borg")
            check_blend(scene)
        return BORG_BLEND
    for group, paths in sources(p).items():
        if group in ("Blender scene", "Moon textures", "Star maps"):
            for src in paths:
                if src.name not in ("blend_paths.py", "prepare_scene.py"):
                    copy(src, out/src.relative_to(ROOT))
    copy(ROOT/"osc/contract.json", out/"osc/contract.json")
    scene = base/"synthwave_pyramids.blend"
    print("Preparing the island in a private folder", flush=True)
    run(*blender_command(), scene, "--python", BLENDER/"review/prepare_scene.py")
    if p["id"] == "synth":
        print("Rebuilding the Planet", flush=True)
        run(*blender_command(), scene, "--python", base/"planet_proto/build_planet.py", "--", "--graft",
            cwd=base/"planet_proto")
        scene.unlink()
        scene = base/"synthwave_planet.blend"
    used = check_blend(scene)
    for path in [*files(base/"textures"), *files(base/"planet_proto/starmaps"), *base.glob("*.blend1")]:
        if path not in used:
            path.unlink()
    return str(scene.relative_to(out))


def stage_launcher(out):
    print("Compiling the show launcher", flush=True)
    source = ROOT/"studio/Show.swift"
    binary = LOCAL/"bin"/(platform.machine() + "-" + sha(source))
    if not binary.exists():
        binary.parent.mkdir(parents=True, exist_ok=True)
        run("swiftc", "-O", source, "-o", binary.with_suffix(".tmp"))
        binary.with_suffix(".tmp").replace(binary)
    copy(binary, out/LAUNCHER)
    info = dict(CFBundleExecutable="Start Show", CFBundleIdentifier="com.bossi3dj.show",
                CFBundleName="Start Show", CFBundlePackageType="APPL", CFBundleVersion="1",
                CFBundleShortVersionString="1.0", NSHighResolutionCapable=True)
    if (out/BORG_BLEND).is_file():
        info["NSMicrophoneUsageDescription"] = "Measure five frequency bands on BlackHole 2ch for Magic. No sound is stored."
    contents = out/APP/"Contents"
    (contents/"Info.plist").write_bytes(plistlib.dumps(info))
    (contents/"Resources").mkdir()
    (contents/"Resources/sha256").write_text(sha(out/"show.json"))
    run("codesign", "--force", "--sign", "-", out/APP)


def check_movie(path, frames, size, fps):
    data = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height,nb_frames,avg_frame_rate", "-of", "json", path])
    stream = json.loads(data)["streams"][0]
    if (int(stream["nb_frames"]) != frames or [stream["width"], stream["height"]] != size
            or Fraction(stream["avg_frame_rate"]) != fps):
        raise ValueError(f"Wrong frame count, size or rate in {path.name}: {stream}")


def stage_robot(out, work):
    data = read(ROBOT/"manifest.json")
    for i, clip in enumerate(data["clips"]):
        if i % 10 == 0:
            print(f"Checking Clip {i + 1} of {len(data['clips'])}", flush=True)
        overlay = LOCAL/"renders"/clip["id"]/"render.json"
        if overlay.exists():
            clip["quality"] = "high"
        for rel in [clip["clip_data"], clip["camera_track"], *clip["passes"].values()]:
            if (work/rel).is_symlink():
                continue
            target = inside(work, rel)
            source = robot_source(rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source)
            if rel in (clip["passes"]["beauty"], clip["passes"]["shadow"]):
                check_movie(source, clip["frames"], data["size"], data["fps"])
                copy(source, out/rel)
    for bd in data["backdrops"]:
        for rel in bd["angles"].values():
            target = inside(work, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            source = robot_source(rel)
            target.symlink_to(source)
            check_movie(source, bd["frames"], data["size"], data["fps"])
            copy(source, out/rel)
    save(work/"manifest.json", data)
    run(sys.executable, "robot/magic/robot_magic.py", work/"manifest.json")
    return mp.read(work/"robot.magic")


def generate(p, out, work, mix):
    dest = out/Path(p["file"]).name
    if p["group"] == "robot":
        root = stage_robot(out, work)
    elif "machines" in p:
        import three_show_magic
        root = three_show_magic.build_project(slots=decks(p))
    elif p["group"] in ("swift", "orchard"):
        root = shader_project(p)
    else:
        run(sys.executable, *p["recipe"], "--out", dest)
        root = mp.read(dest)
    if p["group"] == "three":
        root = mp.edit_global(root, "SceneMix", value=mix / 100)
    for node in root.iter("Node"):
        if node.get("isfFilename"):
            path = shader_path(node.get("isfFilename"))
            for source in shader_files(path):
                copy(source, out/"Shaders"/source.relative_to(MAGIC))
            node.set("isfFilename", str(Path("Shaders")/path.relative_to(MAGIC)))
    for iv in root.iter("InputValue"):
        iv.attrib.pop("absoluteFilename", None)
    mp.write(dest, root)
    return dest


def validate_magic(path, group, project_id=None):
    root = mp.read(path)
    if root.get("actualVersion") != "3":
        raise ValueError("The show needs a Magic 3 project.")
    problems = [msg for level, msg in mp.check(root, path.parent)
                if not (level == "warn" and group == "synth" and msg.startswith("Syphon output is off"))]
    if problems:
        raise ValueError("\n".join(problems[:8]))
    for node in root.iter():
        if node.get("absoluteFilename"):
            raise ValueError("The project contains an absolute media path.")
        asset = node.get("isfFilename") or (node.get("value") if node.get("name") in ("File", "Folder") else "")
        if asset:
            source = inside(path.parent, asset)
            if Path(asset).is_absolute() or not source.is_file():
                raise ValueError(f"Missing or nonportable file: {asset}")
            if node.get("isfFilename"):
                for texture in shader_files(source, path.parent/"Shaders"):
                    if not texture.is_file():
                        raise ValueError(f"Missing shader asset: {texture.name}")
    if group == "three" or project_id == "borg":
        servers = [v["value"] for n in mp.node_table(root) if n["plugin"] == "SyphonClient"
                   for v in n["params"] if v["name"] == "Server"]
        senders = mp.osc_senders(root)
        targets = {(n["ip"], n["port"]) for n in senders}
        expected = ["CAM_OUT - Blender"] if project_id == "borg" else [s["syphon_server"] for s in SLOTS]
        if servers != expected or targets != {("127.0.0.1", "9201")}:
            raise ValueError("The Magic routes do not match the scene host.")
        if project_id == "borg":
            rows = read(path.parent/"osc/contract.json")["controls"]
            addresses = sorted(r["address"] for r in rows if "borg" in (r["blender"] or {}).get("scenes", []))
            if sorted(n["message"] or "" for n in senders) != addresses:
                raise ValueError("The Magic routes do not match the SYNTH-BORG OSC contract.")
    return mp.summary(root)


def verify(folder):
    show = read(folder/"show.json")
    if not show:
        raise ValueError("Missing show.json")
    if (folder/APP).is_dir():
        run("codesign", "--verify", "--strict", folder/APP)
        seal = folder/APP/"Contents/Resources/sha256"
        if seal.read_text() != sha(folder/"show.json"):
            raise ValueError("The show manifest changed.")
    elif show.get("portable"):
        raise ValueError(f"Missing {APP}")
    errors = []
    for rel, expected in show["files"].items():
        path = inside(folder, rel)
        if not path.is_file():
            errors.append("Missing file: " + rel)
        elif stamp(path) != expected:
            errors.append("Changed file: " + rel)
    if errors:
        raise ValueError(errors[0] if len(errors) == 1 else f"{len(errors)} file checks failed. " + "\n".join(errors[:6]))
    if show["id"] == "borg":
        required = {BORG_BLEND, "synth_borg.magic", "osc/contract.json", "blender/scenes/syphon_out.py",
                    "blender/scenes/star_system.py", "blender/blender_osc_bridge.py", "blender/artnet_input.py",
                    "blender/scenes/synth_borg/build.py", "blender/scenes/synth_borg/runtime.py",
                    "blender/scenes/synth_borg/server.py", "blender/scenes/synth_borg/control.html"}
        if "BlackHole meter" in show["sources"]:
            required.add("Runtime/MacOS/borg-meter")
        if (show.get("blend") != BORG_BLEND or show.get("project") != "synth_borg.magic" or
                not show["portable"] or show["slots"] or not required <= show["files"].keys()):
            raise ValueError("The SYNTH-BORG folder needs its Blender scene, controls and portable launcher.")
    validate_magic(inside(folder, show["project"]), PROJECTS[show["id"]]["group"], show["id"])
    if show["portable"]:
        run(folder/LAUNCHER, "--verify", cwd=folder)
    return show


def replace_work(src, dest):
    previous = dest.with_suffix(".previous")
    if previous.exists():
        shutil.rmtree(previous)
    if dest.exists():
        dest.rename(previous)
    try:
        src.rename(dest)
    except OSError:
        if previous.exists():
            previous.rename(dest)
        raise
    if previous.exists():
        shutil.rmtree(previous)


def build(p, mix, authoring_only=False):
    if not p["recipe"]:
        raise ValueError(p["limit"])
    print("Checking source files", flush=True)
    rows, missing = snapshot(p)
    if missing:
        raise ValueError("Missing file: " + missing[0])
    base = LOCAL/"build"
    base.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=base) as tmp:
        work = Path(tmp)
        out = work/"show"
        out.mkdir()
        slots = stage_host(p, out, work) if p["group"] == "three" else []
        blend = stage_blender(p, out, rows, authoring_only) if p["group"] == "synth" else ""
        print("Generating the Magic project", flush=True)
        project = generate(p, out, work, mix)
        metadata = validate_magic(project, p["group"], p["id"])
        sums = {str(path.relative_to(out)): sha(path) for path in files(out)}
        needs = [*p["needs"], f"{platform.machine()} Mac"]
        info = dict(id=p["id"], title=p["title"], variant=p["variant"], portable=not p["limit"],
                    project=project.name, slots=slots, blend=blend, needs=needs, files=sums, sources=rows,
                    created=datetime.now(timezone.utc).isoformat(), mix=mix,
                    version=digest([rows, sums, mix])[:12], render=metadata["render"],
                    xmlSize=len(mp.decode(project.read_bytes())) if (out/"Shaders").is_dir() else 0)
        save(out/"show.json", info)
        if not p["limit"]:
            stage_launcher(out)
        verify(out)
        if snapshot(p) != (rows, []):
            raise ValueError("The source changed during the build. Rebuild the project.")
        replace_work(out, base/p["id"])
        print("Built", info["version"], project.name, flush=True)


def prepare(p):
    if p["limit"]:
        raise ValueError(p["limit"])
    folder = LOCAL/"build"/p["id"]
    print("Checking the selected build", flush=True)
    show = verify(folder)
    if snapshot(p) != (show["sources"], []):
        raise ValueError("Inputs have changed. Rebuild before preparing this show.")
    if not show["portable"] or show["id"] != p["id"]:
        raise ValueError("The build does not match this project.")
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    name = p["id"] + "-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + show["version"]
    with TemporaryDirectory(dir=LOCAL) as tmp:
        out = Path(tmp)/name
        print("Copying the project and assets", flush=True)
        if p["id"] == "borg":
            for rel in (*show["files"], "show.json"):
                copy(inside(folder, rel), out/rel)
            run("/bin/cp", "-cR", folder/APP, out/APP)
        else:
            run("/bin/cp", "-cR", folder, out)
        print("Verifying the new copy", flush=True)
        verify(out)
        if snapshot(p) != (show["sources"], []):
            raise ValueError("Inputs changed during preparation. Rebuild before retrying.")
        zip_path = out.with_suffix(".zip")
        if p["id"] == "borg":
            print("Compressing the portable folder", flush=True)
            run("/usr/bin/ditto", "-c", "-k", "--norsrc", "--keepParent", out, zip_path)
            run("/usr/bin/unzip", "-tq", zip_path)
        out.rename(ARCHIVE/name)
        if zip_path.is_file():
            zip_path.rename(ARCHIVE/zip_path.name)
    print(f"Prepared {ARCHIVE/name}", flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["build", "prepare", "verify"])
    parser.add_argument("project")
    parser.add_argument("--mix", type=int, default=0, choices=range(101))
    parser.add_argument("--authoring-only", action="store_true")
    args = parser.parse_args()
    if args.action == "verify":
        verify(Path(args.project).resolve())
    elif args.action == "build":
        build(PROJECTS[args.project], args.mix, args.authoring_only)
    else:
        prepare(PROJECTS[args.project])
