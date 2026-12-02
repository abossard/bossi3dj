Checking the kit API, round 2 review, and swarm concept files to ground the analysis and rewritten brief.

Inspecting the swarm concept implementation, kit runtime, post-chain notes, and OSC recordings to ground the deeper brief in the actual pipeline and raw materials.

Reading the swarm concept modules and kit runtime files to see the exact simulation, shader, and post-pipeline code.

Reading `swarm` concept source (`simulation.js`, `scene.js`, `check.py`, `CONCEPT.md`) and kit timing/GPU notes.

I have read the kit runtime, post-chain notes, GPU timing notes, round 2 verdict, and swarm concept code; next I am checking the kit builder, OSC contract rows, conformance tests, and post passes to pinpoint remaining integration and verification gaps.

### (1) What a top professional would do that the draft does not ask for

- **Verify the live contract before coding.** `osc/contract.json` already defines `swarm`'s second row as `/vj/sun_angle` (not `/vj/eclipse`, which is Blender-only), marks `/vj/beat` as `float` (so `f.hits.beat` is `undefined`), sets `/vj/shock` trigger threshold at `0.5` (not `0.12`), and includes `/vj/cam` in `core` (so conformance sweeps it).
- **Audit the kit runtime's compute and TBDR traps first.** `three/kit/runtime/post/timing.js` sums overlapping Apple Silicon TBDR passes (causing the ~3.5x timestamp inflation already explained in `docs/port/kit-gpu-notes.md`), never resolves `timestampQueryPool.compute` (overflowing 2048 queries at 1024 compute calls, mid-loop during `?still=1&t=30` and every ~17 s live), and excludes compute ms from `totalGpuMs`. Also, `post/scaler.js` locks `scale = 1.0` when `?fixed=1` is set, so `?fixed=1` cannot test dynamic scaling.
- **Re-engineer the look for the kit's actual HDR + 4x MSAA + Jimenez Karis + AgX chain.** Track `ctx.post.scale` dynamically in `uWorldPerPxAt1` per frame, account for `ctx.post.grade` running before both bloom and composite (replacing the concept's post-bloom shoulder), and keep exact pure black `(0, 0, 0)` untouched for Magic compositing.
- **Diagnose each visual defect to its equation before tuning.** Isolate draw layers to identify the exact source of the calm `x ≈ 1260, y = 400..650` vertical streaks; replace the `y / (1 + 1.25|y|)` flat compression wall and uniform vertical scatter that create the straight muddy stress slab; replace the single `cos(3a) + sin(2a)` contour with varied shard/point/streak shapes plus depth softening.
- **Enforce simulation stability and live-show safety.** Keep spring-damper physics invariant across `30/60/120 Hz` and `dt = 0.1 s` hitches (fixed sub-stepping or unconditional damping), gate `/vj/strobe` to seizure-safe limits (`<= 3 flashes/s`), and budget real scene + compute GPU time near the `4..5 ms` Syphon IPC ceiling in `kit-gpu-notes.md` (not just the `8.0 ms` scaler default).
- **Remove the contradiction in the draft's rules.** `three/tests/kit_smoke.py` launches `three-host`, which the worker rules forbid; validate the kit boundary with `build.mjs` and headless Chrome spies, and hand `three-host` / `kit_conformance.py` to the integrator.

### (2) Rawest materials to start from

- `osc/contract.json` (source of truth for all 17 rows `build.mjs` generates into `dist/kit/rows.js`).
- `three/kit/runtime/{kit,post,controls,replay}.js`, `three/kit/runtime/post/{passes,bloom,scaler,timing}.js`, `three/kit/build.mjs`, and `three/node_modules/three/build/three.webgpu.js` (`WebGPUTimestampQueryPool`, `compute`, `finishCompute`).
- `docs/port/kit-gpu-notes.md` and `docs/port/kit-post-notes.md` (Apple Silicon TBDR timestamp cross-check, 4x MSAA RGSS math, live 4 ms vs 8 ms Syphon soak data).
- Both raw OSC recordings: `docs/port/osc/show__drowning.jsonl.gz` (real live audio behavior and jitter) and `docs/port/osc/three_show__synthetic_sim.jsonl.gz` (Magic v3 aligned song rows `/vj/build`, `/vj/breakdown`, `/vj/drop`, `/vj/drop_env`).
- Concept source and raw 1080p PNGs: `three/scenes/swarm/concepts/swarm/{simulation,scene,controls}.js` and `shots/{calm,build,drop,stress}.png`, plus raw Gravity Lattice frames `three/scenes/gravity_lattice/out/beauty/{idle,drop}_cam1.png`.

### (3) Specific methods and tools

- **WebGPU driver API spy via CDP (`Page.addScriptToEvaluateOnNewDocument`, patterned on `three/tests/kit_post_check.mjs`):** wrap `GPUDevice.createTexture`, `createBuffer`, `createComputePipeline`, `createRenderPipeline`, `createShaderModule`, `GPUCommandEncoder.beginComputePass`, `beginRenderPass`, and `uncapturederror` to prove zero post-init GPU allocations, zero mid-show compiles on first drop or scale switch, and zero validation or query-pool errors.
- **Layer-isolation AOVs and linear value view (`?layer=...`, `?value=1`):** capture isolated passes (`core`, `atm`, `ring`, `debris`, `dust`, `cities`, `stars`) to pinpoint the `x ≈ 1260` calm streaks, inspect fragment overdraw, and verify value hierarchy in luma without color bias.
- **Controlled GPU timing decomposition:** measure uncontended `onSubmittedWorkDone()` wall clock alongside isolated `passes.scene`, `timing.js` `totalGpuMs`, and `timestampQueryPool.compute` (bloom off vs on, compute-only vs render-only) while logging `make status` (`load_1m`, `fps_trustworthy`). Run `?fixed=1` for fixed-1080p cost and unlocked live mode for actual scaler behavior.
- **Pure CPU unit tests (`node --test`):** test the Three-free control shaper across all 17 contract rows, multi-edge `f.hits`, shortest-arc `/vj/hue`, `/vj/beat` float edge detection, seizure-safe strobe gating, `30/60/120 Hz` plus `dt = 0.1 s` stability, and zero JS heap growth over 10,000 ticks.
- **Boundary-corner and two-recording sweeps:** test extreme combinations (`orbit = 0` + `drop`, `sun_angle = 1` + `stress`, 8-step `hue` turn, every `/vj/cam` index) and replay both `.jsonl.gz` recordings through the kit's `?replay=`.

### (4) What, other than you or me, proves the result is right

- **The WebGPU driver and hardware:** zero validation errors, zero `device.lost`, zero post-init GPU resource or pipeline creation across drops and scale transitions, and real scene + compute GPU time within the `4..5 ms` Syphon headroom measured in `kit-gpu-notes.md`.
- **The unmodified kit runtime and contract:** `node three/kit/build.mjs three/scenes/swarm` binds all 17 rows from `osc/contract.json`, `dist/` replays both unmodified `.jsonl.gz` recordings with bit-exact `sha256` determinism across fresh tabs, and `dist/` is ready to pass `python3 three/tests/kit_conformance.py --scene three/scenes/swarm` on `three-host` + `syphon_probe` + `syphon_alpha_check` (all scene rows move real Syphon pixels above idle floor; raw Syphon alpha equals `255`).
- **Real two-slot compositing:** `three/scenes/swarm/tools/mix.py` against unmodified `gravity_lattice/out/beauty/{idle,drop}_cam1.png` passes `hue_overlap <= 0.10`, `add_clip <= 0.05`, `fade_clip <= 0.03`, and pure black `(0, 0, 0)` stays exact `0`.
- **Independent blind visual review:** `shot-reviewer` scores uncherry-picked 480 px contact sheets and full 1080p frames against the frozen rubric (`three/scenes/swarm/review/concepts-rubric.md`), without any self-claimed verdict from the worker.

---

## Rewritten prompt

# Worker brief: swarm production build on kit v0.5

Repo `bossi3dj` (cwd), branch `integration/presentable`. Turn the approved concept in `three/scenes/swarm/concepts/swarm/` into the production Planet-slot scene on `three/kit` v0.5 (`three/scenes/swarm/scene.js` and modules beside it). Keep round 2's visual bar as the floor and fix its three remaining defects at their mathematical and shader roots.

## Read the raw sources first

Read these files before writing code:

1. `AGENTS.md` and `three/kit/API.md`.
2. `osc/contract.json`: inspect every row where `three.scenes` contains `"core"` or `"swarm"`. Do not rely on memory; `/vj/orbit` (`0..1`, default `0.35`) and `/vj/sun_angle` (`0..1`, default `0.4`) are already in `osc/contract.json` (`/vj/eclipse` is a Blender-only row).
3. `three/kit/runtime/{kit,post,controls,replay}.js`, `three/kit/runtime/post/{passes,bloom,scaler,timing}.js`, and `three/kit/build.mjs`.
4. `docs/port/kit-gpu-notes.md` and `docs/port/kit-post-notes.md` (Apple Silicon TBDR timestamp overlap, 4x MSAA RGSS math, live 4 ms vs 8 ms Syphon IPC budget).
5. `three/scenes/swarm/review/round2/verdict.md`, `three/scenes/swarm/review/concepts-rubric.md`, and the raw concept source `three/scenes/swarm/concepts/swarm/{simulation,scene,controls}.js`.
6. Raw OSC recordings `docs/port/osc/show__drowning.jsonl.gz` (real live audio) and `docs/port/osc/three_show__synthetic_sim.jsonl.gz` (Magic v3 song rows).

## What to build

1. **Kit-native scene modules** under `three/scenes/swarm/`:
   - `scene.js` default-exporting `{ name: "swarm", init(ctx), update(f), dispose() }`, plus cleanly separated pure-CPU control module (zero `three` imports), GPU simulation module, and scene/material module.
   - Remove the concept's standalone `RenderPipeline`, `BloomNode`, AgX, and dither passes. Drive `ctx.post.exposure`, `ctx.post.bloom.{strength,radius,threshold}`, and `ctx.post.grade` (optional linear-HDR TSL function set once in `init` and driven by uniforms). Remember `ctx.post.grade` runs before both Jimenez Karis bloom and AgX composite; recalibrate highlight shoulders and bloom energy for the kit's 4x MSAA + Jimenez Karis + AgX chain while keeping pure black `(0, 0, 0)` exact `0`.
   - Update `uWorldPerPxAt1` from live `ctx.post.scale` in `update(f)` (zero allocation) so sprite `minPx` and area-conserving energy hold across scales `0.75`, `0.875`, and `1.0`.
   - Run the particle simulation via `ctx.renderer.compute(...)` in `update(f)` unless `three/kit/API.md` names a compute hook. Pre-compile every render and compute pipeline (`initCompute`, `updateCompute`, all scene materials) in `init(ctx)` so the first drop, stress state, or scale switch never compiles on the hot path.
   - Check `three/node_modules/three/build/three.webgpu.js` (`WebGPUTimestampQueryPool`) against `three/kit/runtime/post/timing.js`: `timing.js` sets `backend.trackTimestamp = true` but never resolves `timestampQueryPool.compute` (2048 queries = 1024 dispatches). Verify whether long `?still=1&t=30` loops (1800 steps) or 1100+ live frames trigger WebGPU validation errors, stalls, or missing compute timing; work around safely if needed without editing `three/kit/`, and record exact reproducer evidence in `three/scenes/swarm/KIT_REQUESTS.md`.

2. **Full contract conformance and control physics** (all 17 rows from `osc/contract.json`):
   - Read controls only from `f.c`, `f.hits`, and `f.peak`. Own zero music analysis.
   - Respect exact contract types and kit semantics:
     - `/vj/orbit` (`f.c.orbit`, `0..1`, default `0.35`): smooth camera from close ring skim (`0`) to whole planet and rings (`1`). Guard against clipping the planet or rings and against screen-filling sprite overdraw at `0`.
     - `/vj/sun_angle` (`f.c.sun_angle`, `0..1`, default `0.4`): rotate sun from thin backlit crescent (`0`) to wide lit side (`1`), keeping planetary ring umbra, view-space rock shading (`uSunDirView`), clip `<= 0.03`, and dark negative space consistent across `0..1`.
     - `/vj/cam` (`f.c.cam`, `int 0..11`, default `0`): support curated distinct camera vantages (for example `min(cam, N)`) that compose cleanly with `/vj/orbit` so `/vj/cam` passes kit conformance sweeps without dead-row failures.
     - `/vj/beat` (`f.c.beat`, `float`, not a trigger): detect rising edges in the shaper (`f.hits.beat` is `undefined`).
     - `/vj/shock` (`f.hits.shock`, `f.peak.shock`, kit threshold `0.5`, `0..1.5`), `/vj/hit` (`f.hits.hit`), and `/vj/drop` (`f.hits.drop`): handle multi-edge frames cleanly and feed the 4-slot overlapping shock buffer.
     - Song rows `/vj/build`, `/vj/breakdown`, `/vj/drop`, `/vj/drop_env`: bind cleanly so both `show__drowning.jsonl.gz` (song rows at 0) and `three_show__synthetic_sim.jsonl.gz` (active song rows) produce strong, distinct states.
     - Keep attack/release shaping, shortest-arc unit-circle `/vj/hue` smoothing, seizure-safe `/vj/strobe` gating (`<= 3 flashes/s`), and deliberate slowly moving 30 s idle behavior.
   - Zero heap allocations in `update(f)`. Seeded randomness only (`ctx.random`).
   - Guarantee integration stability across `30/60/120 Hz` and `dt = 0.1 s` live hitches (fixed sub-stepping or unconditionally stable damping; no Euler blow-up).

3. **Root-cause fixes for the reviewer's three defects** (diagnose first via optional `?layer=` and `?value=1` debug views):
   - **Ring hero and stress clarity:** remove the `yRaw / (1 + 1.25 * abs(yRaw))` flat horizontal slab compression wall in `simulation.js`. Preserve a legible core ring path and gap through `drop` and `stress` while outer and excited particles peel into curved 3D arcs. Fix stress muddiness by preserving value contrast and specular separation instead of compressing all debris into flat dark copper.
   - **Particle shape and depth hierarchy:** replace the uniform `1 + 0.11*cos(3a) + 0.07*sin(2a)` contour on `debrisSprite` with varied procedural archetypes (angular chipped shards, crisp pinpoint glints, velocity-stretched streaks, soft far dust) and depth-based softening that forms a distinct far plane. Avoid uniform pebbles or hearts; discard empty quad corners where helpful to cut 4x MSAA fragment overdraw.
   - **Calm right-limb vertical orange streaks and far depth:** isolate draw layers (`core`, `atm`, `ring`, `debris`, `dust`, `cities`, `stars`) on the calm crop `x = 1180..1320, y = 360..680` at 1080p to prove the exact source of the vertical orange streaks, then eliminate that root cause. Add subtle, twinkle-free far stars and deep dust for depth separation without lifting pure black space.

4. **Warm palette invariant:**
   - Chromatic pixels (`C > 0.04`) in OKLCH hue `230..290 deg` stay `<= 1 %` across every state, across an 8-step `/vj/hue` sweep, and across `/vj/sun_angle` `0..1` (Gravity Lattice owns that band).

## Verification (build every test under `three/scenes/swarm/tests/`, iterate until all pass)

1. **Build and pure CPU tests (no GPU lock needed):**
   - `node three/kit/build.mjs three/scenes/swarm` succeeds and emits all 17 rows into `dist/kit/rows.js`.
   - `node --test three/scenes/swarm/tests/*.test.mjs`: parametrized tests on the pure control shaper covering all 17 contract rows, multi-edge triggers, shortest-arc `/vj/hue` wrap, `/vj/beat` float edge detection, seizure-safe `/vj/strobe` rate cap, `30/60/120 Hz` + `dt = 0.1 s` stability, and flat JS heap across 10,000 ticks.

2. **WebGPU driver spy and headless Chrome captures (always under GPU lock):**
   - Serve the repo root over HTTP on a free port above `18000` (never `19201`, `19210`, `19211`, or `19222`).
   - Run every Chrome job under `python3 tools/gpu_lock.py run --owner scene-planet -- <command>` using `tools/chrome_shared.py` (CDP on `127.0.0.1:19222` or `node tools/chrome_page.mjs`).
   - Instrument `GPUDevice` and `GPUCommandEncoder` via CDP `Page.addScriptToEvaluateOnNewDocument` (as in `three/tests/kit_post_check.mjs`) across calm -> drop -> stress -> scale switches (`1.0`, `0.875`, `0.75`): verify `backend === "webgpu"`, zero console errors, zero WebGPU validation or uncaptured errors, zero `device.lost`, and **zero** post-init `createTexture`, `createBuffer`, `createComputePipeline`, `createRenderPipeline`, or `createShaderModule` calls.
   - Capture 1920x1080 PNGs via the kit's `?replay=...&from=S&still=1&t=T`:
     - `calm`, `build`, and `drop` from `docs/port/osc/show__drowning.jsonl.gz` (windows from concept `traces.json`).
     - Song-row `build`, `breakdown`, and `drop` from `docs/port/osc/three_show__synthetic_sim.jsonl.gz`.
     - `stress` (all core rows at max plus real shock edges), `idle` (30 s with no OSC), and boundary corners (`orbit=0` + `drop`, `orbit=1` + `calm`, `sun_angle=0` and `sun_angle=1` + `drop`).
     - Bit-exact determinism: second capture of `drop` in a fresh tab matches `sha256` identically.

3. **Quantitative image, mix, conformance, and temporal gates (`three/scenes/swarm/tests/check.py`):**
   - Rising mean luma `calm < build < drop`, `clip <= 0.03`, `black_lt002 >= 0.25` in calm and build, pure black floor preserved, `fill_gt005 <= 0.35`, four 5 % borders `<= 0.06`, calm crop `x = 1180..1320, y = 360..680` streak-free.
   - Structural change (mean-matched `1 - SSIM >= 0.30` calm vs build, `>= 0.45` calm vs drop) and discrete particles (`>= 1500` resolved blobs `>= 2 px` in build and drop).
   - OKLCH `230..290 deg <= 1 %` across all states, 8-step `/vj/hue`, and `/vj/sun_angle` sweep.
   - Two-slot mix via `three/scenes/swarm/tools/mix.py` against `three/scenes/gravity_lattice/out/beauty/{idle,drop}_cam1.png`: `hue_overlap <= 0.10`, `add_clip <= 0.05`, `fade_clip <= 0.03`.
   - OSC conformance sweep over all 16 non-`kit_only` rows in `dist/kit/rows.js`: each continuous row swept across `0, 0.25, 0.5, 0.75, 1` (and `/vj/cam` across valid shot indices) moves pixels measurably above the idle floor with monotonic direction (no dead zone, no early saturation); each trigger (`shock`, `hit`, `drop`) and `/vj/beat` edge moves pixels and decays back.
   - Temporal stability: 6 consecutive `1/60 s` frames of smooth motion with no triggers show low, steady Laplacian change (`lap_ratio < 1.65`, `max_isolated_shimmer < 0.001`).

4. **Honest GPU timing reconciliation and scaler check:**
   - Record machine state (`make status`: `load_1m`, `fps_trustworthy`) alongside every timing run.
   - Run two distinct 600-frame live measurements per primary state (`calm`, `build`, `drop`, `stress`):
     - Fixed 1080p (`?fixed=1`, which locks `scale = 1.0` in `scaler.js`): measure `onSubmittedWorkDone()` wall clock (`p50`/`p95`), isolated `passes.scene`, `passes.bloom`, `timing.js` `totalGpuMs`, and compute pass time (`timestampQueryPool.compute` or isolated compute wall clock). Explain clearly in `README.md` why `timing.js`'s pass sum inflates Apple Silicon TBDR timestamps (cross-referencing `docs/port/kit-gpu-notes.md`), which number is true hardware GPU time, and what the true scene + compute cost is against the `4..5 ms` live Syphon IPC target.
     - Unlocked live mode (no `?fixed=1`, no `?scale=`, no `?still=`): observe real dynamic `window.__kit.post.scale` behavior at default budget. If `timing.js`'s TBDR pass-sum inflation forces `post.scale` below `0.875` despite true GPU time being `<= 5 ms`, prove that mechanically and log the exact evidence in `three/scenes/swarm/KIT_REQUESTS.md`.

5. **Visual inspection and deliverables:**
   - Inspect your own full-size 1080p PNGs (and layer/value diagnostics) and iterate on composition, ring path legibility, sprite craft, and stress clarity. Do not write or claim a `shot-reviewer` verdict.
   - Write `three/scenes/swarm/README.md`: build, run, and test commands; full 17-row signal table (address, kind, wire range, mechanism, curve, attack/release, clamp); GPU timing breakdown and TBDR explanation; note that `three-host` integration tests (`kit_smoke.py` and `kit_conformance.py --scene three/scenes/swarm`) remain for the host/integrator.
   - Write `three/scenes/swarm/KIT_REQUESTS.md` for any kit gap found (including `timing.js` TBDR sum inflation, unresolved `timestampQueryPool.compute`, and missing `passes.compute`, if still unfixed).

## Rules

- Follow `AGENTS.md`.
- One writer per area: write only inside `three/scenes/swarm/` (never inside `concepts/`, `review/`, `tools/`, or `runs/`). Never edit `three/kit/`, `three/host/`, `tools/`, `osc/`, or `magic/`. Log kit needs in `three/scenes/swarm/KIT_REQUESTS.md` and work around them.
- No git, no commits, no installs, no network.
- Every GPU job runs under `python3 tools/gpu_lock.py run --owner scene-planet -- <command>`. Never run two GPU jobs at once.
- One shared headless Chrome (`tools/chrome_shared.py`). Never start a second browser, `open`, a viewer, `three-host`, Blender, Godot, or Magic. Nothing may open a window.
- Never bind udp `9200` to `9202`, `9210`, `9211`, `6454`, `19201`, `19210`, `19211`, or `19222`.
- Procedural content only.

