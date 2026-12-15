# Proof of item kit-scene, round 2

State: `git HEAD` 44635b6b at the start and 2928fe6d at the end of the runs (the commits between change no file that the runs use), plus the uncommitted files of `three/scenes/synth_borg/`, `three/kit/build.mjs` (one line) and `osc/contract.json` with the files of `make osc-sync`. Runs of 2026-12-16, 00:10 to 00:29, pane borg-scene-2. `load_1m` 18 at the end of proof run 1, 42 at the end of proof run 2, 67 to 149 during the measures: `fps_trustworthy` is false in each run, so no time number in this file is a base number.

The evidence of round 1 is kept in `artifacts/round-1-old/` and `traces/round-1-old/`.

## The bar (TODO.md, entry `kit-scene`, copied)

- Done when: `node three/kit/build.mjs three/scenes/synth_borg` builds, and `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg` reports an effect for every row of the scene.
- Done when: a Syphon grab on the test name shows the city, by a pixel check.

## The one command

```sh
.venv/bin/python three/scenes/synth_borg/tools/kit_scene_proof.py --out three/scenes/synth_borg/project/kit-scene/artifacts/run-N
```

One GPU job (it takes `tools/gpu_lock.py` itself, owner `borg-scene-2`). Steps, each with its raw output in `artifacts/run-N/`:

0. `tools/package_server.py start`: the page inside `three-host` reads the package from 127.0.0.1:19280. The command stops the server at the end when it started it.
1. `build.txt`: `node three/kit/build.mjs three/scenes/synth_borg`.
2. `unit.txt`: `node --test three/scenes/synth_borg/tests/kit_scene.test.mjs` (46 tests).
3. `conformance.json`: `python3 three/tests/kit_conformance.py --scene three/scenes/synth_borg --out ...` (its own `three-host`, Syphon `THREE_TEST_CONF`, page 19210, OSC 19201). Run alone, it needs `package_server.py start` first, until item `package-serving` lets the host serve the package.
4. `stills/`: `tools/borg_page.mjs --query sway=0`, one still of each pose in the shared headless Chrome (`?still=1&t=2&seed=7`). Each `<pose>.json` holds `__borg.complete`, the shown batches and the console errors.
5. `grab/`: `tools/kit_scene_grab.py --reference stills`: the shared `three-host`, slot `borg`, Syphon `THREE_TEST_BORG`, page 19210, OSC 19201. For each pose (`?seed=7&fixed=1&sway=0&c=cam:N`) it waits until the page report of the host (`grab/page-<pose>.json`, written by the scene once a second) says `complete` for that pose, then grabs once a second until two grabs differ by under 0.2. The control is the kit smoke scene in the same slot and Syphon name, one grab 3 s after load.

`proof.json` holds one entry for each "Done when" line. The command exits 0 only when both are met. Line 1 needs build, unit tests and conformance to exit 0, conformance `pass` true, `/vj/takeover` verified, and an effect for every scene row. Line 2 needs the four Chrome stills complete with no console error, and the grab check to pass.

Both runs started cold: no package server and no `three-host` before the run (`traces/run-N-cold.txt`: `"alive": false`, `"running": false`; after the run the server is stopped again).

## Output of two runs

| | run 1 | run 2 |
|---|---|---|
| exit codes build, unit, conformance, stills, grab | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| package server started by the command | true | true |
| line 1 met | true | true |
| line 2 met | true | true |
| trace | `traces/run-1-proof.txt`, `artifacts/run-1/proof.json` | `traces/run-2-proof.txt`, `artifacts/run-2/proof.json` |

### Line 1: build and an effect for every row

The build writes 16 rows into `dist/` (`build.txt`). Conformance: the sweep, replay and pulse parts pass. All 15 scene rows show an effect on the Syphon frames (`syphon_verdict`). `/vj/takeover` is the kit's own control (`kit_control`, `verified` true).

| row | run 1: Syphon ratio over the idle floor, metric | run 2 |
|---|---|---|
| `/vj/level` | 35.3, max_signed_bias | 25.9, max_signed_bias |
| `/vj/bass` | 6.80, max_signed_bias | 5.37, max_signed_bias |
| `/vj/beat` | 7.64, max_signed_bias | 5.85, max_signed_bias |
| `/vj/hue` | 13.2, max_signed_bias | 12.6, changed_frac |
| `/vj/intensity` | 3452, max_signed_bias | 2535, max_signed_bias |
| `/vj/strobe` | 7.38, max_signed_bias | 13.5, changed_frac |
| `/vj/build` | 9.54, max_signed_bias | 5.77, max_signed_bias |
| `/vj/breakdown` | 32.5, max_signed_bias | 7.68, max_signed_bias |
| `/vj/drop` | 11.8, max_signed_bias | 8.64, max_signed_bias |
| `/vj/drop_env` | 8.54, max_signed_bias | 5.21, max_signed_bias |
| `/vj/cam` | 1642, max_signed_bias | 1205, max_signed_bias |
| `/vj/energy` | 29.4, changed_frac | 45.1, max_signed_bias |
| `/vj/shock` | 13.4, max_signed_bias | 8.73, max_signed_bias |
| `/vj/hit` | 4.83, max_signed_bias | 3.90, max_signed_bias |
| `/vj/city_glow` | 40.0, max_signed_bias | 29.2, max_signed_bias |
| `/vj/takeover` | kit_control, verified | kit_control, verified |

Source: `artifacts/run-N/conformance.json`, `.syphon_sweep.rows[]` (`verdict`, `syphon_verdict`, `syphon_ratio`, `syphon_metric`). A row clears when one of four metrics is at least twice its idle floor and over its minimum (`three/tests/kit_cdp.py:205`). The idle floor (`.syphon_sweep.syphon_idle_floor`):

| run | mad | max_tile_delta | changed_frac | max_signed_bias |
|---|---|---|---|---|
| 1 | 0.324 | 2.31 | 0.0067 | 0.0073 |
| 2 | 0.369 | 2.38 | 0.0088 | 0.0136 |

### Line 2: the Syphon grab shows the city

The bar of `kit_scene_grab.py`: a pose shows the city when its grab has an edge share of 0.01 or more (pixels with a luminance step over 8), a lit share of 0.05 or more (luminance over 12), a mean difference to the control of 2 or more, and a mean difference of 1 or less to the Chrome still of the same pose (review-1 measured 0.0000 on a correctly placed scene). Each reference still must exist. Each pose must be `complete` by the page report and settled. The control must fail the bar.

| pose (`/vj/cam`) | complete (page report) | edges | lit | difference to control | difference to Chrome still | city, run 1 | city, run 2 |
|---|---|---|---|---|---|---|---|
| street (0) | true | 0.0160 | 0.4515 | 157.4 | 0.000 | true | true |
| roof (1) | true | 0.0151 | 0.5435 | 158.5 | 0.000 | true | true |
| high (2) | true | 0.0591 | 0.7035 | 153.7 | 0.000 | true | true |
| orbit (3) | true | 0.2778 | 0.2133 | 163.9 | 0.000 | true | true |
| control (kit smoke) | | 0.0021 | 1.0 | | 157.4 to street | false | false |

Source: `artifacts/run-N/grab/grab.json`, the frames `grab/<pose>.png`, `grab/control.png`, `stills/<pose>.png`, the page reports `grab/page-<pose>.json`. Edges, lit and the differences to the Chrome stills are the same in both runs. The differences to the control differ by 0.002 or less. Frames published: 1479 in run 1, 1600 in run 2, no slot error.

Shown batches (page report and Chrome still, the same in both runs): street 32 coarse, 1 fine, 110 planet, 100 local, 1 ground; roof 68, 1, 178, 100, 1; high 157, 0, 263, 100, 1; orbit 291, 0, 390, 100, 1.

### The gates fail on planted faults

```sh
.venv/bin/python three/scenes/synth_borg/tests/kit_scene_gates_test.py -v
```

It copies the JSON files of `artifacts/run-1` (or `KIT_SCENE_RUN`) and plants one fault at a time. The passing copy gives exit 0. Each of 10 faults gives 1: unit tests fail, conformance exits 1, conformance `pass` false, `/vj/takeover` not verified, one row without effect, stills exit 1, one still not complete, one still with a console error, the grab check fails, one still missing. A missing reference still stops `kit_scene_grab.numbers`. Output: `traces/gates.txt` (3 tests, OK).

## After round 1

Each finding of `review-1.md`, its cause and the change:

1. **Streamed batches not placed on upload.** `hooks.upload` now places the slot at once (origin minus the eye of the last update, `scene.js` upload), and `update` runs `stream.tick` before it places all meshes, so a slot shown in a tick has its place in the same frame. Evidence: the grabs and the Chrome stills now differ by 0.000 in all four poses (round 1: 0.12 to 6.22). The stills, the coverage and the roof selection ran again (below).
2. **A cold start failed.** `kit_scene_proof.py` starts `package_server.py` before conformance and stops it at the end when it started it; `kit_scene_grab.py` starts it too. Evidence: both runs above started with no server and no host (`traces/run-N-cold.txt`) and met both lines.
3. **Gates accepted failures.** Line 1 now needs unit tests, conformance exit 0, conformance `pass` and `/vj/takeover` `verified`; line 2 needs the stills to exit 0, four complete stills without console errors, and every reference still. Evidence: the gate test above.
4. **`settle()` did not check `__borg.complete`; the idle floor text missed `max_signed_bias`.** The scene writes `__borg` (`complete`, `pose`, `shown`, `errors`) once a second into the host's page report (the host command `write_page_report`, `three/host/src/main.rs:428`; only when the slot has a page report, outside `update`). `settle()` waits for `complete` at the right pose before it grabs. The control is grabbed once, 3 s after load. The idle floor table above names all four metrics.

Notes of round 1, also done: `REFERENCE_MAX` is 1.0 (was 10).

### The roof pose after the fix

The first-look finding "the roof pose stands against one flat face" came from finding 1: 49 coarse batches piled at the Planet centre, 718 m in front of the camera (review-1). With the batches placed, the selection ran again:

```sh
.venv/bin/python three/scenes/synth_borg/tools/kit_scene_roof_pick.py --out three/scenes/synth_borg/project/kit-scene/artifacts/roof-pick
```

| stored pose | lit | edges | score = lit x edges |
|---|---|---|---|
| `rise.json tower-roof` (selected) | 0.544 | 0.0151 | 0.0082 |
| `rise.json tower-rise` | 0.400 | 0.0195 | 0.0078 |
| `layers.json layers-low-level` (round 1 choice) | 0.431 | 0.0164 | 0.0071 |
| `layers.json layers-middle-oblique` | 0.338 | 0.0126 | 0.0043 |
| `layers.json layers-low-oblique` | 0.164 | 0.0154 | 0.0025 |
| `route.json deck-outside` | 0.998 | 0.0010 | 0.0010 |
| `route.json bridge-tower` | 0.000 | 0.0000 | 0.0000 |

The roof pose is `rise.json tower-roof` again (535 m over Night Exchange, `frame.js`). Trace: `traces/roof-pick.txt`, `artifacts/roof-pick/roof_pick.json`. The unit test keeps the reach rule of round 1: a pose shows a fine form when a coarse box is within 2210 m of the eye (`neighbourhood.py:121`).

### Black areas after the fix

```sh
.venv/bin/python three/scenes/synth_borg/tools/kit_scene_coverage.py --out three/scenes/synth_borg/project/kit-scene/artifacts/coverage
```

Three Chrome stills of each pose: as is, `?flat=1` (each shell pixel flat grey, front faces), `?flat=2` (both faces). Shares of the frame (trace `traces/coverage.txt`):

| pose | black | no geometry | culled (back faces only) | unlit (drawn, black) |
|---|---|---|---|---|
| street | 0.549 | 0 | 0 | 0.549 |
| roof | 0.457 | 0 | 0 | 0.457 |
| high | 0.297 | 0 | 0 | 0.297 |
| orbit | 0.787 | 0.531 | 0 | 0.255 |

No pixel is a cut-out by face winding. The only pixels without geometry are the space around the Planet in orbit. Every other black pixel is drawn geometry that the moon does not light: the moon (`Borg.Moonlight`, `look.js` `moonOf`) is the only light of this item.

## Changes of this item in the scene

- `/vj/cam` 0 is the street pose, then roof, high, orbit (`frame.js`). With orbit as `/vj/cam` 0 (the contract default, the pose of conformance) 11 rows had no effect in round 1 before the change: the lamps of orbit are under one pixel.
- No camera sway at `/vj/energy` 0 (`shaping.js`); energy still sets the sway.
- Queries for checks: `?sway=0` (a still Syphon frame: the kit has no Syphon output in still mode, `three/kit/runtime/kit.js:172`) and `?flat=1|2` (coverage check, `look.js`).
- The page report of `__borg` inside `three-host` (finding 4).

## The skeleton of the brief

| point | where | evidence |
|---|---|---|
| positions relative to the camera, 64-bit origins | `frame.js` `offsetOf`, `scene.js` `update` and upload | unit test "camera-relative offsets"; grab equals Chrome still (line 2) |
| depth 0.18 m to 180 km | fallback, `frame.js` `depthRange`: near = max(0.18 m, 0.002 x height), far = horizon distance plus the horizon distance of the tallest structure (2600 m) | unit test "depth range". Reversed depth goes to item `planet-scale` (lead, mail 66). Cost: the near plane grows with height (38 m in orbit), so a close object from a high pose clips |
| streaming by cell address in a Worker, budget per frame, no allocation in `update` | `stream.js`, `worker.js` | unit test "streaming" (at most one upload per frame, 16 fine slots, the reach rule) |
| two pipelines, recipes from a data array, finish maps | `look.js` | unit test "every batch key of the package is in one of the two pipelines" |
| stable IDs reachable | `form.js` (`tag` = key << 24 or polygon_id), `__borg.idOf(key, polygonId)` | unit test "GPU form" |
| controls | `shaping.js` | line 1 above, unit test "shaping" |
| package not copied on build | fallback, `tools/package_server.py`: read-only CORS file server of the package on 127.0.0.1:19280; the page in `three-host` reads it there, a browser page under an http server of the repo root reads the repo path (`scene.js` `packageBase`). `dist/` holds no package (`build.mjs` skips `project`). The host root of the package goes to item `package-serving` (lead, mail 66). Cost: a second process beside the host | line 2 and the cold start above |

## Base numbers for `effect-prices` (not trustworthy: `fps_trustworthy` false)

Command per run: `python3 tools/gpu_lock.py run --owner borg-scene-2 -- node three/scenes/synth_borg/tools/borg_page.mjs --out three/scenes/synth_borg/project/kit-scene/artifacts/run-N/measure --measure 600`, table: `.venv/bin/python three/scenes/synth_borg/tools/kit_scene_numbers.py <dir> --json three/scenes/synth_borg/project/kit-scene/traces/run-N-numbers.json`. Headless Chrome, 1920 x 1080, 600 frames, scene pass of `ctx.post.gpu`.

Run 1 (`traces/run-1-numbers.json`):

| pose | draw calls | triangles | scene GPU ms median / p95 | JS heap MB | GPU buffers MB | first full frame ms | load_1m before, after | fps_trustworthy |
|---|---|---|---|---|---|---|---|---|
| orbit | 1566 | 11.03 M | 8.03 / 11.58 | 1270 | 1121 | 16449 | 140, 145 | false |
| high | 216 | 6.64 M | 4.76 / 7.24 | 1138 | 1121 | 11715 | 116, 129 | false |
| roof | 130 | 6.36 M | 4.29 / 6.35 | 1138 | 1121 | 12190 | 79, 110 | false |
| street | 156 | 6.31 M | 4.44 / 6.59 | 2300 | 1121 | 3834 | 67, 78 | false |

Run 2 (`traces/run-2-numbers.json`):

| pose | draw calls | triangles | scene GPU ms median / p95 | JS heap MB | GPU buffers MB | first full frame ms | load_1m before, after | fps_trustworthy |
|---|---|---|---|---|---|---|---|---|
| orbit | 1566 | 11.03 M | 8.20 / 12.09 | 1255 | 1121 | 10975 | 130, 123 | false |
| high | 216 | 6.64 M | 4.66 / 7.25 | 1141 | 1121 | 5347 | 135, 126 | false |
| roof | 130 | 6.36 M | 4.18 / 6.35 | 1138 | 1121 | 4367 | 149, 134 | false |
| street | 156 | 6.31 M | 4.22 / 6.58 | 1144 | 1121 | 3544 | 143, 148 | false |

Draw calls, triangles and GPU bytes are the same in both runs.

## Warnings

- **Times are not base numbers.** Every measure ran with `fps_trustworthy` false (`load_1m` 67 to 149). The first full frame and the GPU times hold the noise of a loaded machine; the street JS heap of run 1 (2300 MB) is one sample during a collection. Remeasure the times on a quiet machine.
- **The host's own 60 Hz check misses 3 rows in run 2.** `host_check_verdict` is `no_effect` for `/vj/bass`, `/vj/drop_env` and `/vj/hit` in run 2 (all 15 are `effect` in run 1). The Syphon sweep finds an effect for all 15 rows in both runs (ratio 3.90 to 3452). These three rows change only the lamp emission, which is a small share of the frame.

## Known faults

- Orbit: no lamp is visible from 19 km; lamp polygons are under one pixel.
- 30 % to 55 % of the street, roof and high frames is drawn geometry without light (coverage table).
- JS heap about 1.14 GB: the start set (708 batches, 21.9 M corners) stays in JS arrays after the upload.
- Orbit has 1566 draw calls: 291 coarse slots, 390 planet batches with 2 groups each, 100 local batches.
