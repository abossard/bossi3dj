# Brief: Robot A look, round 2, in vork (#33, Robot stream step 2c)

Repo `/Users/abossard/Desktop/projects/bossi3dj`, branch `integration/presentable`, main checkout shared with other sessions. Read `AGENTS.md`, `robot/CONTRACTS.md`, `robot/vork/NOTES.md` (the render path of round 1 and its numbers), `robot/vork/{scene_builder,encode,magic_composite,render_clips,wedges}.py`, `robot/build/review/rubric-vork-r1.md` (the frozen rubric, unchanged for this round), `robot/build/review/vork_sheets.py`, `robot/build/gltf/NOTES.md`, `docs/port/look/question.md` (Robot A and the motion rubric), Magic's shaders `/Applications/Magic.app/Contents/MacOS/Modules/Layers/{Mask,Blend,Transparency}.fs` (read only), `robot/magic/robot_magic.py` (how `robot.magic` composites). vork 0.6.3: `vork help` topics `materials`, `lights`, `fog`, `compositor`, `images`, `profiles`, `render`; examples in `~/.local/lib/vork/examples`.

## Where things stand

Round 1 rendered `mocap_uppercut_jab` (front, side) into `robot/package/v1` and every technical check passes (validator, unchanged `robot.magic`, projection, seams, clean Matte edges). The shot review against the frozen Robot A rubric failed every shot on the look: "pale beige, plastic-looking Android, no coloured rim on the plate, no haze, the visor a tiny orange slit, grainy contact shadow", and at Hit frame 87 a lifted foot "hovers over a detached shadow". Motion and edges passed.

A root cause found after the review: `Mask.fs` multiplies the input by the whole mask pixel (`IMG_THIS_PIXEL(inputImage) * maskCol`), and `robot.magic` masks beauty with itself, so Magic shows rgb² and a² of the beauty file. Round 1 lifted materials to pale values to survive that. `robot.magic` must stay unchanged, so the beauty file must carry values whose square is the intended straight colour and alpha.

## Goal

The Android on screen in Magic reads as the Robot A reference frame ("Real Steel" arena fights, the orange haze of "Blade Runner 2049" Las Vegas): one hard warm key, strong coloured rims (cyan or teal against the amber key) that separate the silhouette on both Angles, dark machined metal and coated panels with roughness variation and edge wear that hold at 1080p, a rich emissive visor or head light that reads as a light source and is not clipped to white, haze and dust that give the Android depth (aerial perspective and light scattering in the key on its own pixels; anything outside the Matte goes into a Backdrop plate proposal), a clean contact shadow.

- Encoder: write beauty so that Magic's composite (`magic_composite.composite_robot_magic` with the actual Mask) equals a straight-alpha over of the intended picture within 1/255 on covered pixels and on edges (black, white, `greeble_01`); state the maths and its 8-bit precision in the notes and test it with parametrized `unittest` cases in `robot/vork/tests/`.
- Lookdev on the composite, never on the raw beauty: every look number is measured after the Magic composite, with and without the drop-tier effect chain.
- Contact shadow: no visible grain at 1:1 (measure the Shadow Pass's local standard deviation in the unshadowed floor and inside the shadow; render the shadow at more samples or filter it guided by depth, and report the cost).
- Foot at Hit 87: measure the sole height of both feet from `android.glb` (`vork ask`) on frames 80 to 95 on both Angles and say whether the foot is in a step (in the air in the capture) or should be planted; do not change the motion, report it.
- A Backdrop plate proposal for Robot A (dark arena floor, haze, light shafts, the giant's silhouette far behind in haze for scale) rendered in vork from both solo Shot Cameras as a short loop to `robot/build/probe/vork/r2/plates/`, not into the package (adding or replacing a Backdrop changes the show; the user decides).
- Iterate on the anchor frames 0, 34, 53, 87 and 115 on both Angles; when the numbers meet the bars, re-render both Clips into the package with `render_clips.py --force` and rebuild the review sheets with `vork_sheets.py` (also over your plate proposal).

## Acceptance

- Unchanged: `python3 robot/magic/manifest.py robot/package/v1/manifest.json` passes; `python3 magic/magicproj.py check robot/package/v1/robot.magic` 0 errors, 0 warnings; `git diff --exit-code robot/package/v1/robot.magic`; `clip_complete.py` on both Clips; `robot/build/review/vork_projection.py` 0 points off the Android; seam MAD under 2 against `idle_guard` frame 0.
- `.venv/bin/python -m unittest discover robot/vork/tests` passes, including the new encoder cases.
- Look numbers after the Magic composite on the plate, both Angles, every anchor frame: rim share (silhouette band pixels whose hue is cyan-teal and luma above the plate's p90) and its contrast against the plate; key-to-fill ratio on the torso; visor peak and its chroma (not white, above the body's p99); metal value range (p5, p50, p95) and roughness variation visible as luma variance on panels; clipped pixels above 252/255 under the drop grade under 3 % outside the visor and speculars; Shadow Pass grain as above. Pick the bars from the reference look, write them in the notes before tuning, and report against them.
- Timings: seconds per frame of the chosen settings (bar: under 20 s per frame on this machine).
- Notes: update `robot/vork/NOTES.md` (round 2 section: the Mask finding and fix, look choices with numbers, timings, the plate proposal, the Hit 87 foot finding, what is still missing). No em dashes.

## Rules

- Write only: `robot/vork/`, `robot/build/probe/vork/`, new review scripts in `robot/build/review/`, and in `robot/package/v1` only `mocap_uppercut_jab__front` and `__side` Pass files and `quality/` markers. Do not change `robot.magic`, `robot/magic/`, `robot/CONTRACTS.md`, the Manifest, `robot/build/gltf/`, the rubric, or anything outside `robot/`.
- Do not run Blender at all, headless included. Work from `robot/build/gltf/`, the Clip Data and the package, with vork and Python.
- Open no windows and steal no focus: no `open`, no browser, no image viewers, no Syphon viewers, no GUI apps. vork renders stay offscreen; previews are files on disk. Do not judge images by eye beyond numbers; the reviewer judges the sheets.
- Shared GPU: `nice -n 5`, one vork render at a time. Never bind udp 9201, 9202, 9203 or 6454; never publish a Syphon server.
- Long commands run in the foreground or are waited for with an `until [ -f DONE ]` loop; do not leave background jobs running when you finish.
- Do not commit, push, stash, reset or switch branches; leave changes for review.
- When done, print: pass or fail per acceptance line, the look numbers against their bars, seconds per frame, files changed.
