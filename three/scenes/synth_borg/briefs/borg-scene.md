# Pane borg-scene: item kit-scene

You build the item `kit-scene` of `three/scenes/synth_borg/project/TODO.md`: the first Three.js scene of the city on `three/kit`. It shows the city from the package through the kit's Syphon path. It is the skeleton that every later item builds on, so its structure counts more than its look.

1. Read `three/scenes/synth_borg/project/BRIEF.md`, then in `TODO.md` the sections "How an item closes", "Limits for builders" and the entry `kit-scene`.
2. Read the kit: `three/kit/API.md` in full, `three/kit/build.mjs`, `three/kit/smoke/scene.js`, and one production scene for its patterns (`three/scenes/swarm/scene.js`, `materials.js`, `tests/`, `tools/capture.mjs`). Read `docs/port/kit-gpu-notes.md` for the GPU time that the Syphon path carries.
3. Read the package: `three/scenes/synth_borg/project/city-package/proof/PACKAGE.md`, `PROOF.md` and the wishes in `review-1.md`. The package is in `city-package/artifacts/package/` (2.77 GB, not in Git). `three/scenes/synth_borg/tests/city_package.test.mjs` shows how to read it.
4. Do the two kit changes that the user allowed: add `project` to the skip list in `three/kit/build.mjs`, and add `synth_borg` to `three.scenes` of the rows in `osc/contract.json` that this scene honours now. Run `make osc-sync` and `make osc-test`. Declare a row only when the scene shows an effect for it; later items add their rows.
5. Write `three/scenes/synth_borg/scene.js` and its modules. Keep the old study files (`study.js`, `surface.js`, `index.html`, `build.py`, `review.mjs`) as they are; `surface.js` holds finishes that you may reuse.
6. Write the checks under `three/scenes/synth_borg/tests/` and `tools/`, run them, and write `three/scenes/synth_borg/project/kit-scene/proof/PROOF.md`. Send the mail of "Limits for builders". Then wait for mail from the lead.

This item is done when every "Done when" line of the entry has its evidence in `PROOF.md`.

The skeleton, in order of weight:
- **Positions relative to the camera.** Each batch has a 64-bit origin. Subtract the camera position from the origin in 64-bit floats on the CPU, and give the GPU only small 32-bit offsets. The camera sits at the origin of the render space. Depth from 0.18 m to 180 km: use the reversed depth buffer of the renderer if the kit lets you (`three/kit` owns the renderer: ask the lead for a kit change if it needs one).
- **Streaming by cell address.** Load the ground, the planet level and the local batches at start. Stream the fine and the coarse form of the patches near the camera in a Worker (fetch, triangles, transfer), with a fixed budget of work for each frame and no allocation in `update`. Show the coarse form until the fine form is ready. A hard switch is enough here; the item `approach` makes the switch invisible.
- **Few pipelines.** One material for the shell keys and one for the lamp keys is the default: material index as a vertex attribute, recipe values from a small data texture. Use `materials.json` and the maps of the package for albedo, metal and roughness, and the lamp colours for emission. No atmosphere, no shadows, no reflections in this item: the item `effect-prices` adds each one with its price.
- **Stable IDs stay reachable.** Keep `polygon_id` to the GPU or to a lookup that a later picking and flux check can use.
- **Controls.** The core rows drive exposure and emission in a plain way. `/vj/cam` selects stored poses: take them from `studio/local/synth-borg/flight/*.json` (orbit, a high view, a roof view, a street view at Night Exchange), and keep their source in the code.
- **The package is not copied on each build.** Find a way that the host and a browser both serve it (a link in the scene folder, or a path that the host serves), and state it in `PROOF.md`.

Measure and record in `PROOF.md`, for four poses (orbit, high, roof, street): draw calls, triangles, `ctx.post.gpu` scene time (median and 95th percentile of 600 frames), memory of the page, and the time from a cold start to the first full frame. State `load_1m` and `fps_trustworthy` with each number. These numbers are the base for `effect-prices`.

Rules of this item:
- One shared `three-host` and one shared headless Chrome, through `tools/three_host.py` and `tools/chrome_shared.py`; test ports and test Syphon names only; every GPU job through `python3 tools/gpu_lock.py run --owner borg-scene -- <command>`.
- `three-host` renders 0 frames while the screen is locked. Develop in the shared headless Chrome, and take the Syphon grab when `ioreg -n Root -d1 -a | grep -A1 CGSSessionScreenIsLocked` shows no `<true/>`.
- You may write `three/scenes/synth_borg/`, the one line in `three/kit/build.mjs`, and `osc/contract.json` with the files that `make osc-sync` rewrites. Everything else is read only.
- A page check or a capture runs with `?seed=` and `?still=1&t=` so that it repeats.
