# Handover of item kit-scene (2026-12-15, pane borg-scene)

Read first: `briefs/borg-scene.md`, TODO.md entry `kit-scene`, `three/kit/API.md`.

## State

Done:
- Kit changes allowed by the user: `project` in the skip list of `three/kit/build.mjs`; `/vj/city_glow` has `three.scenes ["synth_borg"]` in `osc/contract.json`. `make osc-sync` and `make osc-test` pass (77 tests, OK).
- Scene modules in `three/scenes/synth_borg/`: `scene.js` (entry), `package.js` (read arrays, key table), `form.js` (GPU form: per-corner vertices, fan or ear clipping, `tag` = key << 24 | polygon_id, shell triangles then lamp triangles), `frame.js` (64-bit poses, depth range rule, offsets), `stream.js` (Blender streaming rule, fixed slots, budget per frame), `worker.js` (module Worker: fetch, form, transfer), `look.js` (one shell material, one lamp material, uniform arrays of recipes, finish maps, moon), `shaping.js` (controls to exposure, emission, hue, sway, pose). Old study files are unchanged.
- `tests/kit_scene.test.mjs`: all pass (triangulation, GPU form of 5 real batches, keys, poses, offsets, depth range, streaming of 4 poses with a fake Worker, every control row moves a look value, strobe at most 3 Hz).
- `tools/borg_page.mjs` (stills and 600-frame measures in the shared headless Chrome, takes the GPU lock itself), `tools/kit_scene_numbers.py` (table from the measure files), `tools/package_server.py` (read-only CORS file server of the package on 127.0.0.1:19280, for three-host).
- Lead's answer (mail 66): reversed depth goes to item `planet-scale`, the host root of the package to the new item `package-serving`. Keep both fallbacks, state them and their cost in PROOF.md. Do not change `three/kit/runtime` or `three/host`.

Dev numbers of all four poses (headless Chrome, 600 frames each, `artifacts/dev/*-measure.json`). Not usable as base numbers: `load_1m` was 309 to 360 and `fps_trustworthy` false. Remeasure on a quiet machine.

| pose | draw calls | triangles | scene GPU ms median / p95 | first full frame ms |
|---|---|---|---|---|
| orbit | 1566 | 11.0 M | 8.0 / 12.6 | 6680 |
| high | 218 | 6.6 M | 5.0 / 7.2 | 4538 |
| roof | 132 | 6.4 M | 4.3 / 6.0 | 2874 |
| street | 156 | 6.3 M | 4.8 / 6.6 | 2187 |

Orbit has 1566 draws: 291 coarse slots, 390 planet batches (2 draws each), 100 local batches. Candidate for `effect-prices` or a later item: merge planet batches per face, or cull local batches from orbit. JS heap 1.17 GB and GPU buffers 1.12 GB: the start set (ground, planet, local: 708 batches, 21.9 M corners) stays in JS arrays after upload. Files: `artifacts/dev/`.

## Open

1. Final measure run of the four poses into `artifacts/run-1/` and `artifacts/run-2/`; table with `kit_scene_numbers.py --json traces/run-N-numbers.json`.
2. Host: `python3 three/scenes/synth_borg/tools/package_server.py start`, then `python3 tools/three_host.py start --slot borg=three/scenes/synth_borg/dist,THREE_TEST_BORG,19210` (check the API for the test slot and name), then `grab borg --out ...png`. Not tested: whether the WKWebView page (tauri://) may fetch http://127.0.0.1:19280 and start a module Worker. Check the screen lock first: `ioreg -n Root -d1 -a | grep -A1 CGSSessionScreenIsLocked`.
3. A pixel check of the grab that says "the city is there" (compare with `?stream=0&c=level:0` or a frame of the empty page; count lamp-coloured pixels and edges).
4. `python3 tools/gpu_lock.py run --owner borg-scene -- python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg`: it copies `dist/` to /tmp (no package there; the page reads it from the file server, so start that first).
5. PROOF.md with each "Done when" line, the commands and two runs; mail `PROOF READY kit-scene` to borg-lead.

## Known faults

- `--alloc` (heap sampling profile including collected objects) made the live orbit measure hang for hours (pid 8103 held the GPU lock). Without it the run ends. All CDP calls now end after 180 s, the sampler after 120 s.
- Orbit frame (dev review round dev-1): no coloured lights visible from 19 km; lamp polygons are below one pixel. Street frame: lamps faint, no glow (bloom is off on purpose).

## Commands

```sh
node three/kit/build.mjs three/scenes/synth_borg
node --test three/scenes/synth_borg/tests/kit_scene.test.mjs
node three/scenes/synth_borg/tools/borg_page.mjs --out three/scenes/synth_borg/project/kit-scene/artifacts/run-1 --measure 600
.venv/bin/python three/scenes/synth_borg/tools/kit_scene_numbers.py three/scenes/synth_borg/project/kit-scene/artifacts/run-1
```
