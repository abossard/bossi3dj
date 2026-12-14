from pathlib import Path
from tempfile import TemporaryDirectory
import json
import plistlib
import subprocess
import time

from studio.build import copy, run, stage_host
from studio.live import input_project
from studio.projects import LOCAL, MAGIC, PROJECTS, ROOT, THREE, digest, read, save, sources, stamp

NAME = "Three Live"
OUT = LOCAL/"native"
APP = OUT/NAME/(NAME+".app")
ZIP = OUT/(NAME+".zip")
PREVIEW = OUT/"check"/(NAME+".mp4")
SCENES = ("dawn_carrier", "swarm", "swarm_variations", "worldwalker",
          "orbital_machine", "tidal_engine", "gravity_lattice")


def source_key():
    if not (THREE/"host/Cargo.toml").is_file():
        return None
    runtime = sources(PROJECTS["three"])
    paths = [*runtime["Scene kit"], *runtime["Scene host"], ROOT/"osc/contract.json",
             MAGIC/"magicproj.py", MAGIC/"magic_modules_v3.json", MAGIC/"synthwave_magic.py",
             ROOT/"studio/live.py", ROOT/"studio/build.py", ROOT/"studio/logo.svg",
             ROOT/"studio/native/ThreeLive.swift", ROOT/"studio/native/Drive.html", Path(__file__)]
    for name in (*SCENES,"native_set"):
        base = THREE/"scenes"/name
        paths += [base/"scene.js", *base.glob("*.js")]
    if not all(path.is_file() for path in paths):
        return None
    return digest({str(path.relative_to(ROOT)): stamp(path) for path in set(paths)})


def status():
    key = source_key()
    if not key:
        return None
    report = read(OUT/"build.json", {})
    current = (key == report.get("sources") and APP.is_dir() and ZIP.is_file()
               and stamp(ZIP) == report.get("sha256"))
    capture = read(PREVIEW.with_suffix(".json"), {})
    motion = (current and key == capture.get("sources") and PREVIEW.is_file()
              and stamp(PREVIEW) == capture.get("sha256"))
    return {"ready": current, "version": key[:10], "size": ZIP.stat().st_size if current else 0,
            "preview": motion}


def stage(work, resources):
    base = work/"native_set"
    for name in SCENES:
        for source in (THREE/"scenes"/name).glob("*.js"):
            copy(source, base/name/source.name)
    for source in (THREE/"scenes/native_set").glob("*.js"):
        if source.name != "controls.js":
            copy(source, base/"switch"/source.name)
    (base/"scene.js").write_text('export {default} from "./switch/scene.js";\n')
    run("node", THREE/"kit/build.mjs", base)
    kit = base/"dist/kit"
    (kit/"controls.js").rename(kit/"wire.js")
    copy(THREE/"scenes/native_set/controls.js", kit/"controls.js")
    (base/"dist").rename(resources/"Stage")


def application(work, folder):
    contents = folder/(NAME + ".app")/"Contents"
    resources = contents/"Resources"
    resources.mkdir(parents=True)
    copy(ROOT/"studio/logo.svg", resources/"logo.svg")
    iconset = work/"ThreeLive.iconset"
    iconset.mkdir()
    icon = work/"icon.svg"
    icon.write_text((resources/"logo.svg").read_text().replace('viewBox="0 0 40 40"',
                    'viewBox="-12 -12 64 64" width="1024" height="1024"').replace('<g stroke=',
                    '<rect x="-9" y="-9" width="58" height="58" rx="13" fill="#17191c"/><g stroke='))
    for n in (16, 32, 128, 256, 512):
        for scale, suffix in [(1, ""), (2, "@2x")]:
            pixels = str(n*scale)
            subprocess.run(["sips", "-s", "format", "png", "-z", pixels, pixels, icon, "--out",
                            iconset/f"icon_{n}x{n}{suffix}.png"], check=True, stdout=subprocess.DEVNULL)
    run("iconutil", "-c", "icns", iconset, "-o", resources/"ThreeLive.icns")
    stage_host({"machines": []}, work, work)
    runtime = work/"Runtime"
    (contents/"Helpers").mkdir()
    (runtime/"MacOS/three-host").rename(contents/"Helpers/three-host")
    framework = contents/"Frameworks/Syphon.framework"
    (framework/"Versions").mkdir(parents=True)
    (runtime/"Frameworks/Syphon.framework/Versions/A").rename(framework/"Versions/A")
    (framework/"Versions/Current").symlink_to("A")
    for name in ("Syphon", "Resources"):
        (framework/name).symlink_to("Versions/Current/" + name)
    run("codesign", "--force", "--sign", "-", framework)
    (work/"osc").rename(resources/"osc")
    defaults = {row["address"].removeprefix("/vj/"): row["default"]
                for row in json.loads((resources/"osc/contract.json").read_text())["controls"]
                if row["group"] in ("Drive","Skin","Pulse effects")}
    model = (ROOT/"studio/native/Drive.html").read_text()
    model = model.replace("__ENGINE__", (THREE/"scenes/native_set/engine.js").read_text())
    (resources/"Drive.html").write_text(model.replace("__DEFAULTS__", json.dumps(defaults)))
    copy(resources/"Drive.html", folder/"Inside Dawn Carrier.html")
    for license in runtime.glob("*.LICENSE"):
        license.rename(resources/license.name)
    stage(work, resources)
    binary = contents/"MacOS"/NAME
    binary.parent.mkdir()
    run("swiftc", "-O", "-target", "arm64-apple-macosx26.0", "-F", THREE/"host/frameworks", "-framework", "Syphon",
        "-Xlinker", "-rpath", "-Xlinker", "@executable_path/../Frameworks",
        ROOT/"studio/native/ThreeLive.swift", "-o", binary)
    info = dict(CFBundleDisplayName=NAME, CFBundleExecutable=NAME, CFBundleName=NAME,
                CFBundleIdentifier="ch.bossi3dj.ThreeLive", CFBundlePackageType="APPL",
                CFBundleIconFile="ThreeLive.icns", LSMinimumSystemVersion="26.0",
                CFBundleShortVersionString="1.1", CFBundleVersion="2",
                NSHighResolutionCapable=True, NSPrincipalClass="NSApplication",
                NSAppTransportSecurity={"NSAllowsLocalNetworking": True})
    (contents/"Info.plist").write_bytes(plistlib.dumps(info))
    run("codesign", "--force", "--sign", "-", contents.parent)
    run("codesign", "--verify", "--strict", "--deep", contents.parent)


def build():
    key = source_key()
    if not key:
        raise ValueError("Build Three Live in the Three Show checkout with the scene kit, host and npm packages.")
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp)
        folder = work/NAME
        application(work, folder)
        rows = [r for r in json.loads((ROOT/"osc/contract.json").read_text())["controls"]
                if {"core", "native_set"}.intersection(r.get("three", {}).get("scenes", []))]
        for row in rows:
            effects = row["three"].get("effects", {})
            row["plain"] = effects.get("native_set", effects.get("core", row["plain"]))
        (folder/(NAME + ".magic")).write_bytes(input_project(rows))
        scene = next(r for r in rows if r["address"] == "/vj/scene")
        guide = [
            NAME, "", "Open Three Live.app on an Apple silicon Mac. Magic is optional.",
            "Use the up and down arrows to change scenes. Keys 1 to 9 select camera positions.",
            "Press Space for Launch or Drop. P sends a pulse. F opens full screen. Esc returns.",
            "Select OSC controls to open the mixer. Effects on and Bypassed compare the lens and grade with the source.",
            "Select Drive and open the model to test the energy system without changing the show.",
            "The Body camera shows the wet channels. Send camera 11 in The Crossing or 4 in Dawn Carrier.",
            "Set /vj/time_scale to 0 to hold motion or 0.5 for normal speed. Manual focus uses /vj/autofocus 0.",
            "To use music, send audio to BlackHole 2ch. Open Three Live.magic in Magic.",
            "OSC input    127.0.0.1 UDP 9201",
            "Syphon       THREE_LIVE - three-host",
            "Controls     http://127.0.0.1:9210/", "",
            "Send the scene number to /vj/scene.",
            *(f"{s['wire']:>2}    {s['name']}" for s in scene["stops"]), "",
            "For manual flight, set /vj/flight_auto to 0. Wait for Ready. Send 1 then 0 to /vj/launch.",
            "For Orbital Swarm, drag on the picture. Release to send a wave.",
            "Use Orbit and Sun Angle in Swarm (2). Use Shear, Collapse, Datum, Glow, Key and Camera Speed in Gravity Lattice (12).",
            "Send 1 then 0 for each trigger. Send integer controls as whole numbers.",
            *(f"{r['address']:<20} {r['kind']:<8} {r['min']}..{r['max']:<4} default {r['default']:<5} {r['plain']}" +
              ("\n    " + "   ".join(f"{s['wire']} {s['name']}" for s in r["stops"])
               if r.get("stops") and r != scene else "") for r in rows)]
        (folder/"OSC.txt").write_text("\n".join(guide) + "\n")
        archive = work/(NAME + ".zip")
        run("ditto", "-c", "-k", "--norsrc", "--keepParent", folder, archive)
        if key != source_key():
            raise ValueError("The scenes changed during the build. Prepare the show again.")
        if (OUT/NAME).exists():
            previous = OUT/"archive"/str(time.time_ns())
            previous.mkdir(parents=True)
            (OUT/NAME).rename(previous/NAME)
        folder.rename(OUT/NAME)
        archive.replace(ZIP)
        save(OUT/"build.json", {"sources": key, "sha256": stamp(ZIP)})
        print(ZIP)


if __name__ == "__main__":
    build()
