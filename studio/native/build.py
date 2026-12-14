from pathlib import Path
from tempfile import TemporaryDirectory
import json
import plistlib
import subprocess

from studio.build import copy, run, stage_host
from studio.live import input_project
from studio.projects import LOCAL, ROOT, THREE

NAME = "Three Live"
OUT = LOCAL/"native"
SCENES = ("dawn_carrier", "swarm", "swarm_variations", "worldwalker",
          "orbital_machine", "tidal_engine", "gravity_lattice")


def stage(work, resources):
    base = work/"native_set"
    for name in SCENES:
        for source in (THREE/"scenes"/name).glob("*.js"):
            copy(source, base/name/source.name)
    copy(THREE/"scenes/native_set/scene.js", base/"switch/scene.js")
    (base/"scene.js").write_text('export {default} from "./switch/scene.js";\n')
    run("node", THREE/"kit/build.mjs", base)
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
    for license in runtime.glob("*.LICENSE"):
        license.rename(resources/license.name)
    stage(work, resources)
    binary = contents/"MacOS"/NAME
    binary.parent.mkdir()
    run("swiftc", "-O", "-F", THREE/"host/frameworks", "-framework", "Syphon",
        "-Xlinker", "-rpath", "-Xlinker", "@executable_path/../Frameworks",
        ROOT/"studio/native/ThreeLive.swift", "-o", binary)
    info = dict(CFBundleDisplayName=NAME, CFBundleExecutable=NAME, CFBundleName=NAME,
                CFBundleIdentifier="ch.bossi3dj.ThreeLive", CFBundlePackageType="APPL",
                CFBundleIconFile="ThreeLive.icns",
                CFBundleShortVersionString="1.0", CFBundleVersion="1",
                NSHighResolutionCapable=True, NSPrincipalClass="NSApplication",
                NSAppTransportSecurity={"NSAllowsLocalNetworking": True})
    (contents/"Info.plist").write_bytes(plistlib.dumps(info))
    run("codesign", "--force", "--sign", "-", contents.parent)
    run("codesign", "--verify", "--strict", "--deep", contents.parent)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp)
        folder = work/NAME
        application(work, folder)
        rows = [r for r in json.loads((ROOT/"osc/contract.json").read_text())["controls"]
                if {"core", "native_set"}.intersection(r.get("three", {}).get("scenes", []))]
        (folder/(NAME + ".magic")).write_bytes(input_project(rows))
        scene = next(r for r in rows if r["address"] == "/vj/scene")
        guide = [
            NAME, "", "Open Three Live.app. Magic is optional.",
            "To use music, send audio to BlackHole 2ch. Open Three Live.magic in Magic.",
            "OSC input    127.0.0.1 UDP 9201",
            "Syphon       THREE_LIVE - three-host",
            "Controls     http://127.0.0.1:9210/", "",
            "Send the scene number to /vj/scene.",
            *(f"{s['wire']:>2}    {s['name']}" for s in scene["stops"]), "",
            "Send 1 then 0 for each trigger. Send integer controls as whole numbers.",
            *(f"{r['address']:<20} {r['kind']:<8} {r['min']}..{r['max']:<4} {r['plain']}" for r in rows)]
        (folder/"OSC.txt").write_text("\n".join(guide) + "\n")
        archive = work/(NAME + ".zip")
        run("ditto", "-c", "-k", "--keepParent", folder, archive)
        if (OUT/NAME).exists():
            (OUT/NAME).rename(work/"previous")
        folder.rename(OUT/NAME)
        archive.replace(OUT/archive.name)
        print(OUT/archive.name)


if __name__ == "__main__":
    build()
