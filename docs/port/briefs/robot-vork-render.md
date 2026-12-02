# Brief: Robot Clips rendered in vork at final quality, Robot A look (#33, Robot stream step 2b)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions. Read `AGENTS.md`, `robot/README.md`, `robot/CONTRACTS.md` (Manifest, Pass files, Clip Data), `robot/build/DESIGN.md` ("Shot Cameras", "Passes and render", "Mocap Clips"), `docs/port/look/question.md` (the frozen rubric: Robot Scene option A plus the motion rubric), `robot/build/gltf/NOTES.md` (the glTF export of step 2a: `android.glb`, `giant.glb`, `cameras.json`, parity numbers), `robot/build/encode_passes.py` and `robot/build/review/library_render.sh` (today's Blender path, for the formats), `robot/build/review/beauty_alpha_check.py`, `robot/magic/manifest.py` (the validator). vork 0.6.3: `vork help` and the topics `sdk`, `nodes`, `animation`, `cameras`, `lights`, `materials`, `fog`, `compositor`, `render`, `profiles`, `outputs`, `limits`, `diagnostics`; examples in `~/.local/lib/vork/examples` (`compositor-bloom.json`, `fog-interior.json`, `vfx-*`); the Python SDK is in `~/.local/lib/vork/python`.

## Where things stand

The Robot Scene's Clips are rendered ahead and played by Magic from `robot/package/v1` (Manifest, per Clip a beauty `.mov` with the Matte as alpha, a Shadow Pass and a Depth Pass `.mov`, Clip Data JSON). Magic draws a Backdrop plate, then the Shadow Pass, then beauty, and cuts Angles at any frame. The current package is Blender Eevee at low quality with the old motion, which the user rejected. The motion is now rebuilt (capture speed, planted feet, inertialized joins) and exported as glTF with sub-millimetre parity. The user chose look A for the Robot Scene: one hard key, coloured rim lights, volumetric dust, dark floor with reflections, the opponent's scale read through haze ("Real Steel" arena fights, the orange haze of "Blade Runner 2049" Las Vegas). The user's bar: much better than before, final quality, tradeoffs reported with numbers.

## Goal

A vork render path for the Clip Library, proven on one Move, `mocap_uppercut_jab` (both solo Angles, `front` and `side`, 116 frames each), written into `robot/package/v1` in the existing format so `robot/package/v1/robot.magic` plays it unchanged:

- `robot/vork/` holds the scene builder (Python, vork SDK `Session`, one scene per Clip from `android.glb`, the Move's animation, the Angle's camera from `cameras.json`), the Robot A look (lights, materials replaced by name with OpenPBR metals and coatings that hold up at 1080p, atmosphere, floor), the render driver and the encoder.
- Final quality: `std/final`, or `std/path` where a measured comparison shows it pays; motion blur from the shutter (start at 0.25 frame, as the Blender path did after 0.5 smeared fast Hits), depth of field on the Android, bloom on the visor and speculars. Report seconds per frame for each profile tried, and the chosen settings.
- The Matte: the beauty background stays transparent so the Backdrop shows through. Atmosphere that cannot live outside the Matte goes onto the Android's own pixels (extinction and in-scatter by distance) and into a note for the Backdrop plates; bloom and motion blur must not leave a dark fringe or a hard cut at the Matte edge over a bright and a dark plate.
- Passes as `robot/CONTRACTS.md` says: beauty QuickTime Animation (qtrle) 8-bit RGBA, straight alpha as Magic expects (check what the existing `.mov` files hold); shadow ProRes 422 grey from vork's `shadow_catcher` channel on a catcher floor (0 = no shadow); depth ProRes 422 HQ 10-bit grey, metres / 20 clamped, 1 where the Android is absent. 1920x1080, 30 fps, the Clip's frame count.
- Clip Data for the rendered Clips from the rebuilt `robot.blend` (`build_robot.py export` into a scratch package, then copy only these Clips' files); the Manifest keeps every Clip, frame count and path; only these Clips' `quality` becomes `high` and the top-level `quality` becomes `mixed`.
- One command renders any list of Clip ids, resumable per Clip (a Clip complete at this quality is skipped), so the rest of the library follows the same way.

## Acceptance

- `python3 robot/magic/manifest.py robot/package/v1/manifest.json` passes; `python3 magic/magicproj.py check robot/package/v1/robot.magic` reports 0 errors and 0 warnings and `robot.magic` is byte-identical to before (`git diff --exit-code robot/package/v1/robot.magic`).
- `robot/build/review/clip_complete.py` and `robot/build/review/beauty_alpha_check.py` pass on both Clips (adapt the latter in a new file if it assumes Blender output); ffprobe shows the codecs, size, rate and frame counts above.
- Projection check: the Clip Data points of every frame land on the Android in the rendered beauty (alpha above 0.5 within 3 px of the head, hand and foot points), and the depth Pass at those pixels matches Clip Data depth within 5 cm.
- Seams: frame 0 and the last frame of both Clips match the guard Idle pose: render frame 0 of `idle_guard` on each Angle and report mean absolute difference against both Clips' first and last frames (8-bit units; bar under 2).
- Motion rubric numbers: re-run the foot-contact measurement on the rendered result (planted feet in world space under 1 cm per planted frame), from the glb, and report it per Clip.
- Contact sheets for review in `robot/build/probe/vork/sheets/`: 480 px tiles, frames at every Hit, Hit plus 2, start, end and four even steps, each composited the way Magic does (Backdrop plate `greeble_01`, Shadow Pass, beauty), plus the same frames over plain black and plain white. At most 36 tiles per sheet. Do not judge the images yourself beyond numeric checks; the reviewer judges them.
- Timings in `robot/build/probe/vork/timings.json`: per Clip and Pass, wall seconds per frame, profile, samples, resolution, GPU name.
- Pure functions (encoding maths, Manifest update, frame selection) have parametrized `unittest` tests in `robot/vork/tests/`, run by `python3 -m unittest discover robot/vork/tests`.
- Notes in `robot/vork/NOTES.md`: how to run, look decisions with numbers, what Robot A asks for that this path does not do yet (with a plan), the exact Makefile diff for a `robot-vork` target and for installing the SDK in `make venv`. No em dashes.

## Rules

- Write only: `robot/vork/`, `robot/build/probe/vork/`, new review scripts in `robot/build/review/`, and in `robot/package/v1` only the two Clips' Pass files, their `clip_data`, their `quality/` markers and `manifest.json` (only the `quality` fields). Do not change `robot.blend`, `build_robot.py`, `robot/magic/`, `robot.magic`, the Makefile, or anything outside `robot/`.
- Install the vork SDK into the repo's `.venv` from `~/.local/lib/vork/python` (`uv pip install --python .venv/bin/python ...`); no other new dependencies beyond numpy and pillow already there.
- The GPU is shared: render with `nice -n 5`, one vork render at a time. One Blender at a time: check `pgrep -i blender` before a Blender run and wait with an `until` loop if one runs; background Blender only (`-b`). Never open Blender, Godot or Magic GUIs, never stop the user's apps.
- Never bind udp 9201, 9202, 9203 or 6454; never publish a Syphon server.
- No windows on screen until 15:00 CET on 2026-12-02 (the user presents): no `open`, no browser or preview pages, no image viewers, no Syphon viewers, no GUI apps. Headless Blender (`-b`) and offscreen vork renders are fine.
- Do not commit, push, stash, reset or switch branches; leave changes for review.
- When done, print: pass or fail per acceptance line, the headline numbers (seconds per frame, profile, the projection and seam numbers), files changed.
