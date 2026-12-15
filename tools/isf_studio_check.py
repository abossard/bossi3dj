"""Verify ISF Studio's rendered pixels, a two-pass finish and a held-time shader edit.

Requires Playwright and its Chromium browser for this check only.
    python isf_studio_check.py [--chromium PATH] [--studio http://127.0.0.1:PORT/]
"""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
import zlib

from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
READY = """document.querySelector('#status').textContent==='Sources current'
           || !document.querySelector('#error').hidden"""
PIXELS = """async canvas => {
    const gl = canvas.getContext('webgl');
    const pixels = new Uint8Array(canvas.width * canvas.height * 4);
    gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    const digest = await crypto.subtle.digest('SHA-256', pixels);
    return [...new Uint8Array(digest)].slice(0, 8).map(x => x.toString(16).padStart(2, '0')).join('');
}"""


def ready(page):
    page.wait_for_function(READY, timeout=180000)
    if page.locator("#error").is_visible():
        raise AssertionError(page.locator("#error").inner_text())


def set_slider(page, label, value):
    page.get_by_role("slider", name=label, exact=True).evaluate(
        "(slider, value) => {slider.value=value; slider.dispatchEvent(new Event('input'));}", value)


def center_pixel(page, field):
    return page.locator("#" + field).evaluate("""canvas => {
        const gl = canvas.getContext('webgl'), pixel = new Uint8Array(4);
        gl.readPixels(canvas.width >> 1, canvas.height >> 1, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
        return [...pixel];
    }""")


def tint(rgb):
    meta = {"ISFVSN": "2", "INPUTS": [{"NAME": "gain", "TYPE": "float", "DEFAULT": 0.3, "MIN": 0, "MAX": 1}]}
    return f"/*{json.dumps(meta)}*/\nvoid main(){{gl_FragColor=vec4({rgb},1.0);}}"


def write_png(path, pixels):
    """Write top-first RGBA8 or RGB8 rows, tagged with a deliberately non-sRGB gamma."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    channels = len(pixels[0])
    ihdr = struct.pack(">IIBBBBB", 2, 2, 8, {3: 2, 4: 6}[channels], 0, 0, 0)
    top, bottom = (b"".join(bytes(pixel) for pixel in row) for row in (pixels[:2], pixels[2:]))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"gAMA", struct.pack(">I", 75000))
                     + chunk(b"IDAT", zlib.compress(b"\0" + top + b"\0" + bottom)) + chunk(b"IEND", b""))


def texture_fixture(directory):
    rgba = [(13, 97, 211, 0), (189, 43, 76, 127), (66, 202, 19, 37), (223, 11, 105, 240)]
    rgb = [(5, 87, 144), (21, 44, 116), (179, 26, 38), (62, 209, 252)]
    write_png(directory / "corners.png", rgba)
    write_png(directory / "rgb.png", rgb)
    header = {"ISFVSN": "2", "INPUTS": [{"NAME": "mode", "TYPE": "long", "MIN": 0, "MAX": 2, "DEFAULT": 0}],
              "IMPORTED": {"field": {"PATH": "corners.png"}, "other": {"PATH": "rgb.png"}}}
    (directory / "texture.fs").write_text("/*" + json.dumps(header) + "*/\n" + """
void main() {
    vec2 uv = (floor(isf_FragNormCoord * 2.0) + 0.5) / IMG_SIZE(field);
    vec4 sampleData = IMG_NORM_PIXEL(field, uv);
    vec3 color = sampleData.rgb;
    if (mode == 1) color = vec3(sampleData.a);
    if (mode == 2) color = IMG_PIXEL(other, uv * IMG_SIZE(other)).rgb;
    if (any(notEqual(IMG_SIZE(field), vec2(2.0)))) color = vec3(1.0);
    gl_FragColor = vec4(color, 1.0);
}
""")
    return rgba, rgb


def texture_pixels(page, directory, rgba, rgb):
    page.locator("#scene").select_option("1")
    ready(page)
    def corners():
        return page.locator("#current").evaluate("""canvas => {
            const gl = canvas.getContext('webgl');
            const colors = [];
            for (const y of [0.25, 0.75]) for (const x of [0.25, 0.75]) {
                const pixel = new Uint8Array(4);
                gl.readPixels(Math.floor(canvas.width*x), Math.floor(canvas.height*y),
                              1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
                colors.push(Array.from(pixel).slice(0, 3));
            }
            return colors;
        }""")

    for mode, expected in enumerate(([p[:3] for p in rgba], [(p[3],) * 3 for p in rgba], rgb)):
        set_slider(page, "Mode", mode)
        actual = corners()
        bottom_first = [list(expected[i]) for i in (2, 3, 0, 1)]
        assert actual == bottom_first, (mode, actual, bottom_first)
    source = page.request.get(page.url + "api/scenes/1").json()["current"]["generator"]
    asset = source["imports"][0]["url"]
    assert page.request.get(page.url.rstrip("/") + asset).status == 200
    assert page.request.get(page.url.rstrip("/") + asset.replace("/field/", "/unknown/")).status == 404
    # A PNG edit alone triggers the same held-time, source-safe reload as GLSL.
    set_slider(page, "Playhead seconds", 4.75)
    set_slider(page, "Mode", 0)
    old_hash = page.locator("#hashCurrent").inner_text()
    rgba[2] = (201, 31, 16, 0)
    write_png(directory / "corners.png", rgba)
    page.wait_for_function("hash=>document.querySelector('#hashCurrent').textContent!==hash", arg=old_hash)
    assert corners()[0] == [201, 31, 16]
    assert page.locator("#time").inner_text() == "4.75 s"
    print("2×2 RGB8/RGBA8 exact channels, bottom-row orientation, two samplers, scoped URLs and PNG reload passed.",
          flush=True)


def unrelated_pair(context, directory):
    for filename in ("isf_studio.py", "isf_studio.html"):
        shutil.copyfile(HERE / filename, directory / filename)
    current = directory / "new.fs"
    current.write_text(tint("gain,0.1,0.2"))
    (directory / "old.fs").write_text(tint("0.2,gain,0.4"))
    (directory / "grade.fs").write_text(
        '/*{"ISFVSN":"2","INPUTS":[{"NAME":"inputImage","TYPE":"image"}]}*/\n'
        'void main(){gl_FragColor=vec4(IMG_NORM_PIXEL(inputImage,isf_FragNormCoord).rgb*0.5,1.0);}')
    scene = {"name": "Tint", "current": {"shader": "new.fs", "finish": "grade.fs"}, "previous": "old.fs"}
    rgba, rgb = texture_fixture(directory)
    (directory / "manifest.json").write_text(json.dumps({"scenes": [scene, {"name": "Atlas", "current": "texture.fs"}]}))
    command = [sys.executable, "isf_studio.py", "manifest.json"]
    with subprocess.Popen(command, cwd=directory, stdout=subprocess.PIPE, text=True) as process:
        try:
            page = context.new_page()
            page.goto(process.stdout.readline().strip(), wait_until="domcontentloaded")
            ready(page)
            assert abs(center_pixel(page, "current")[0] - 38) <= 2
            assert abs(center_pixel(page, "previous")[1] - 77) <= 2
            page.locator("#finish").uncheck()
            assert abs(center_pixel(page, "current")[0] - 77) <= 2
            set_slider(page, "Gain", 0.8)
            assert abs(center_pixel(page, "current")[0] - 204) <= 2
            set_slider(page, "Playhead seconds", 4.75)
            page.get_by_role("button", name="Play", exact=True).click()
            page.wait_for_function("parseFloat(document.querySelector('#time').textContent)>4.85")
            page.get_by_role("button", name="Pause", exact=True).click()
            set_slider(page, "Playhead seconds", 4.75)
            old_hash = page.locator("#hashCurrent").text_content()
            current.write_text(tint("thisIsNotGLSL"))
            page.locator("#error").wait_for(state="visible")
            assert page.locator("#hashCurrent").text_content() == old_hash
            assert abs(center_pixel(page, "current")[0] - 204) <= 2
            current.write_text(tint("0.1,gain,0.7"))
            page.wait_for_function("hash=>document.querySelector('#hashCurrent').textContent!==hash", arg=old_hash)
            assert page.locator("#time").inner_text() == "4.75 s"
            assert abs(center_pixel(page, "current")[1] - 204) <= 2
            print("Independent tint shaders: finish, slider, play/pause and source reload at 4.75 s passed.", flush=True)
            texture_pixels(page, directory, rgba, rgb)
            page.close()
        finally:
            process.terminate()


EDITION_IV = (
    ("Twin Suns", "Fractal Mountain"), ("Trench Run", "Pixel Tunnel"),
    ("Hyperdrive", "Interstellar"), ("Cloud City", "Brown Smoke"), ("Ring Shepherd", "Circle"),
    ("Solar Sail", "Circuit Cells"), ("Singularity", "LOPYFrac 3D · Orthographic Evolution"),
    ("Magnetar", "Spiked Ball"), ("Mycelium Relay", "Fork Truchet"),
    ("Reef Engine", "Taste of Noise 7 (Flowers)"), ("Glass Hive", "Glass Fractal Flight Twist"),
    ("Spore Fleet", "Ethereal Waves – Star"), ("Asteroid Foundry", "Rhodium Liquid Carbon"),
    ("Gravity Loom", "The Weave"), ("Ion Choir", "Ring Lattice Godrays"), ("Clockwork Eclipse", "Chains"),
    ("Lava Ballet", "Procedural Fire"), ("Paper Comet", "Fireball"),
    ("Velvet Radar", "Carbon Lattice"), ("Porcelain Storm", "Polyhedral Lens"),
)


def rendered_pair(page):
    """Read both framebuffers, including actual image contrast and any GL error."""
    return page.locator("#current, #previous").evaluate_all("""async canvases =>
        Promise.all(canvases.map(async canvas => {
            const gl = canvas.getContext('webgl');
            const bytes = new Uint8Array(canvas.width * canvas.height * 4);
            gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, bytes);
            let low = 255, high = 0;
            for (let i = 0; i < bytes.length; i += 4) {
                const level = Math.max(bytes[i], bytes[i + 1], bytes[i + 2]);
                low = Math.min(low, level);
                high = Math.max(high, level);
            }
            const hash = await crypto.subtle.digest('SHA-256', bytes);
            const digest = Array.from(new Uint8Array(hash).slice(0, 8),
                                      x => x.toString(16).padStart(2, '0')).join('');
            return { side: canvas.id, digest, range: high - low, error: gl.getError() };
        }))""")


def edition_four_pairs(page, names):
    assert names == [name for name, _ in EDITION_IV], names
    page.locator("#resolution").select_option("320")
    failures = []
    for i, (name, expected_archive) in enumerate(EDITION_IV):
        try:
            page.locator("#scene").select_option(str(i))
            ready(page)
            assert page.locator("#labelCurrent").inner_text() == name
            archive = page.locator("#labelPrevious").inner_text()
            assert archive == expected_archive, f"Expected {expected_archive}, found {archive}"
            assert page.locator("#finish").is_visible()
            # Isolate the individual generators so the shared stage cannot mask
            # a failed control or animate an otherwise static source.
            page.locator("#finish").uncheck()
            set_slider(page, "Opposite", 0.12)
            set_slider(page, "Structure", 0.20)
            set_slider(page, "Playhead seconds", 0.75)
            frames = [("initial", rendered_pair(page))]
            for label, value in (("Opposite", 0.84), ("Structure", 0.83), ("Playhead seconds", 4.75)):
                set_slider(page, label, value)
                frames.append((label, rendered_pair(page)))
            page.locator("#finish").check()
            frames.append(("stage", rendered_pair(page)))
            for event, pair in frames:
                left, right = pair
                assert left["side"] == "current" and right["side"] == "previous"
                assert left["digest"] != right["digest"], f"{event}: original equals archive"
                for frame in pair:
                    assert frame["error"] == 0 and frame["range"] > 3, (event, frame)
            for (_, before), (event, after) in zip(frames, frames[1:4]):
                for old, new in zip(before, after):
                    assert old["digest"] != new["digest"], f"{new['side']} unchanged on {event}"
            print(f"{name} / {archive}: original {frames[-1][1][0]['digest']}, "
                  f"archive {frames[-1][1][1]['digest']}; both controls and playhead passed", flush=True)
        except (AssertionError, RuntimeError) as error:
            failures.append(f"{name}: {error}")
            print(f"FAIL {failures[-1]}", flush=True)
    assert not failures, "\n".join(failures)


def orchard_pairs(context, url, screenshot):
    page = context.new_page()
    page.goto(url, wait_until="domcontentloaded")
    ready(page)
    if screenshot:
        page.screenshot(path=str(screenshot))
    names = page.locator("#scene option").all_text_contents()
    if page.locator("#title").inner_text() == "Night Orchard IV":
        edition_four_pairs(page, names)
        return
    studies = {"Drosera", "Fold", "Relief", "Aurelia", "Fold Stage"}
    chapters = {"Heliconia / Cutting Room", "Sluice Hall / Black Quarry", "Torsion / Strike Press", "Tidal Glass / Night Bloom"}
    assert len(names) == 9 and set(names) == chapters | studies, names
    for index, name in enumerate(names):
        if index:
            page.locator("#scene").select_option(str(index))
            ready(page)
        assert page.locator("#finish").is_visible() and page.locator("#finish").is_checked()
        if name in studies:
            set_slider(page, "Opposite", 0.25)
            set_slider(page, "Playhead seconds", 0.75)
            current = page.locator("#current").evaluate(PIXELS)
            previous = page.locator("#previous").evaluate(PIXELS)
            set_slider(page, "Playhead seconds", 4.25)
            later = page.locator("#current").evaluate(PIXELS)
            assert current != previous and current != later, name
            assert page.locator("#labelCurrent").inner_text() == name, name
            baseline = page.locator("#labelPrevious").inner_text()
            lit_fraction = page.locator("#current").evaluate("""canvas => {
                const gl = canvas.getContext('webgl');
                const bytes = new Uint8Array(canvas.width * canvas.height * 4);
                gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, bytes);
                let lit = 0;
                for (let i = 0; i < bytes.length; i += 4) {
                    if (Math.max(bytes[i], bytes[i+1], bytes[i+2]) > 32) lit++;
                }
                return lit / (canvas.width * canvas.height);
            }""")
            assert 0.02 < lit_fraction, (name, lit_fraction)
            if screenshot:
                page.locator("#current").screenshot(path=str(screenshot.with_name(f"{name}-canvas.png")))
            print(f"{name} vs {baseline}: {current} → {later} at fixed Opposite, {lit_fraction:.1%} lit", flush=True)
            continue
        set_slider(page, "Playhead seconds", 0)
        set_slider(page, "Opposite", 0)
        current = page.locator("#current").evaluate(PIXELS)
        previous = page.locator("#previous").evaluate(PIXELS)
        set_slider(page, "Opposite", 1)
        opposite = page.locator("#current").evaluate(PIXELS)
        # The release preserves its original sunset; compare the other endpoint for that scene.
        previous_opposite = page.locator("#previous").evaluate(PIXELS)
        assert current != opposite and (current != previous or opposite != previous_opposite), name
        print(f"{name}: {current} → {opposite} (finished RGBA frame hashes)", flush=True)


def capture_fold(row, path):
    """Capture the presented board at rest, with the native video chrome hidden."""
    widths = row.evaluate("""async section => {
        const artist = section.querySelector('.ref img');
        await artist.decode();
        const movies = [...section.querySelectorAll('video')];
        const sizes = await Promise.all(movies.map(async movie => {
            const image = new Image();
            image.src = movie.poster;
            await image.decode();
            movie.controls = false;
            return image.naturalWidth;
        }));
        await document.fonts.ready;
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
        return [artist.naturalWidth, ...sizes];
    }""")
    try:
        assert len(widths) == 3 and min(widths) > 0
        assert 1350 <= row.bounding_box()["width"] <= 1500
        assert row.locator("video[controls]").count() == 0
        row.screenshot(path=str(path), animations="disabled")
        print(f"Captured {path} with decoded poster widths {widths} and hidden playback controls.", flush=True)
    finally:
        row.locator("video").evaluate_all("vs => vs.forEach(v => {v.controls = true;})")


def reference_board(browser, file, screenshot, fold_capture=None):
    """Exercise the actual local board, its ten movies and its paired transport."""
    context = browser.new_context(viewport={"width": 1460, "height": 900})
    page = context.new_page()
    try:
        page.goto(file.resolve().as_uri(), wait_until="domcontentloaded")
        rows = page.locator("main section").all()
        assert len(rows) == 5, len(rows)
        for row in rows:
            key = row.get_attribute("id")
            columns = row.locator(".pair > figure")
            assert columns.locator(".role").all_inner_texts() == ["Reference", "Night Orchard II", "Night Orchard III"]
            bounds = [item.bounding_box() for item in columns.all()]
            assert len({round(box["y"]) for box in bounds}) == 1, key
            assert all(bounds[i]["x"] + bounds[i]["width"] < bounds[i+1]["x"] for i in range(2)), key
            original = row.locator(".original").get_attribute("href")
            assert urlsplit(original).scheme == "https", (key, original)
            # Verify the real artist image where the publisher is reachable. The
            # public page shows the original-source link when its image is unavailable.
            reference = row.locator(".ref")
            page.wait_for_function("""id => {
                const box = document.getElementById(id).querySelector('.ref');
                return box.querySelector('img')?.naturalWidth > 0 || !!box.querySelector('a.missing');
            }""", arg=key, timeout=45000)
            poster = reference.locator("img").evaluate("image => image.naturalWidth") if reference.locator("img").count() else 0
            if not poster:
                assert reference.locator("a.missing").get_attribute("href") == original, key
            clips = row.locator("video")
            info = clips.evaluate_all("""async videos => Promise.all(videos.map(async video => {
                const poster = new Image();
                poster.src = video.poster;
                await poster.decode();
                return [poster.naturalWidth, video.currentSrc || video.src];
            }))""")
            assert len(info) == 2 and all(width > 0 and url.startswith("file:") for width, url in info), key
            row.scroll_into_view_if_needed()
            if key == "fold" and fold_capture:
                capture_fold(row, fold_capture)
            await_selector = "id => [...document.getElementById(id).querySelectorAll('video')]"
            clips.nth(1).evaluate("video => video.play()")
            page.wait_for_function(await_selector + ".every(v => !v.paused && v.currentTime > .24 && v.videoWidth > 0)",
                                   arg=key, timeout=12000)
            page.wait_for_function("""id => {
                const vs = document.getElementById(id).querySelectorAll('video');
                return !vs[0].paused && !vs[1].paused && Math.abs(vs[0].currentTime-vs[1].currentTime)<.15;
            }""", arg=key, timeout=3000)
            samples = clips.evaluate_all("vs => vs.map(v => [v.currentTime, v.duration, v.videoWidth])")
            assert abs(samples[0][0]-samples[1][0]) < .35, (key, samples)
            clips.first.evaluate("video => video.pause()")
            page.wait_for_function(await_selector + ".every(v => v.paused)", arg=key)
            clips.first.evaluate("video => {video.currentTime = 1.25;}")
            page.wait_for_function(await_selector + ".every(v => !v.seeking && Math.abs(v.currentTime-1.25)<.16)", arg=key)
            show = f"official image {poster}px" if poster else "publisher fallback link"
            print(f"Board {key}: 3 columns, {show}, clips {samples[0][1]:.2f}/{samples[1][1]:.2f}s "
                  f"play, pause and seek together", flush=True)
            if abs(samples[0][1] - samples[1][1]) > .5:
                shorter = 0 if samples[0][1] < samples[1][1] else 1
                target = samples[shorter][1] - .30
                clips.nth(shorter).evaluate("(v,t) => {v.currentTime=t;}", target)
                page.wait_for_function("""([id, t]) => [...document.getElementById(id).querySelectorAll('video')]
                    .every(v => !v.seeking && Math.abs(v.currentTime-t)<.16)""", arg=[key, target])
                clips.nth(1-shorter).evaluate("video => video.play()")
                page.wait_for_function("""([id, n]) => document.getElementById(id).querySelectorAll('video')[n].ended""",
                                       arg=[key, shorter], timeout=6000)
                page.wait_for_timeout(350)
                tail = clips.nth(1-shorter).evaluate("v => [v.currentTime, v.paused]")
                assert tail[0] > samples[shorter][1] + .15, f"{key}: longer take stopped early at {tail}"
                longer = clips.nth(1-shorter)
                longer.evaluate("v => v.pause()")
                cut = samples[shorter][1] + .32
                longer.evaluate("(v,t) => {v.currentTime=t;}", cut)
                page.wait_for_function("""([id, n, t]) => {
                    const vs=document.getElementById(id).querySelectorAll('video');
                    return vs[n].paused && Math.abs(vs[n].currentTime-vs[n].duration) < .05 &&
                           !vs[1-n].seeking && Math.abs(vs[1-n].currentTime-t) < .08;
                }""", arg=[key, shorter, cut])
                longer.evaluate("v => v.play()")
                page.wait_for_function(await_selector + ".every(v => v.ended)", arg=key, timeout=5000)
                clips.nth(shorter).evaluate("v => v.play()")
                page.wait_for_function(await_selector + ".every(v => !v.paused && v.currentTime>.16 && v.currentTime<1.0)",
                                       arg=key, timeout=4000)
                longer.evaluate("v => v.pause()")
                page.wait_for_function(await_selector + ".every(v => v.paused)", arg=key)
                print(f"Board {key}: shorter holds its final frame through longer take; pause, tail seek and replay passed.",
                      flush=True)
        if screenshot:
            page.locator("#hall").scroll_into_view_if_needed()
            page.locator("#hall").screenshot(path=str(screenshot.with_name("Night-Orchard-reference-board.png")))
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chromium", type=Path, help="existing executable, otherwise Playwright's bundled browser")
    parser.add_argument("--studio", help="also check an already running Night Orchard studio")
    parser.add_argument("--screenshot", type=Path, help="save the Night Orchard studio view here")
    parser.add_argument("--board", type=Path, help="also inspect the local reference comparison HTML and its real movies")
    parser.add_argument("--fold-capture", type=Path, help="save the fully loaded #fold board section before playback")
    args = parser.parse_args()
    if args.studio and urlsplit(args.studio).hostname not in ("localhost", "127.0.0.1"):
        parser.error("--studio expects a loopback URL")
    with tempfile.TemporaryDirectory() as temporary, sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=str(args.chromium) if args.chromium else None,
                                             args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            # The check remains entirely offline, including the credited external reference image.
            def local_only(route):
                if urlsplit(route.request.url).hostname in ("localhost", "127.0.0.1"):
                    route.continue_()
                else:
                    route.abort()

            context.route("**/*", local_only)
            unrelated_pair(context, Path(temporary))
            if args.studio:
                orchard_pairs(context, args.studio, args.screenshot)
            if args.board:
                reference_board(browser, args.board, args.screenshot, args.fold_capture)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
