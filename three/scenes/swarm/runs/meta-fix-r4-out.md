Reading the swarm scene code, kit v0.7 API, test scripts, and round 3 review to ground the analysis and rewritten brief in the actual files.

Reading the swarm scene source, test harness, and kit v0.7 runtime to identify raw artifacts, actual root-cause paths, and measurable verification methods.

Reading the remaining shader, simulation, test, and kit timing files to ground the root-cause methods and checks.

Reading the rest of the test harness, kit v0.7 timing code, and review rubrics to ground the deeper brief.

### (1) What a top professional does here that the brief does not ask for

- **Proves each defect's mechanism before editing shaders.** Isolate `?layer=core|atm|ring|debris|dust` and compare pixel edges against the analytical 3D projection of `coreGeo` (`R = 0.996`) and `uSunDir`.
- **Resolves the contradiction in Fix 1.** At `y = 430..490`, the projected right limb of `coreGeo` sits near `x = 1280` (`947 + 334`), so a binary Z-test clips flat `THREE.Sprite` quads along a hard edge even on a round sphere. Fix the real cause (Z-sliced sprite quads, polygon faceting, or shadow edge) while keeping the disc interior dark and foreground rings sharp.
- **Treats Fix 2 in perceptual sRGB + AgX space, not raw linear space.** In `materials.js`, `palMid() * terminator * sunForward * 0.055` peaks ~2x brighter than dayside `palLow() * 0.24` right beside `ndots = -0.14`, then sRGB gamma turns the zero-crossing into a cliff. Separate `?layer=core` from foreground drop debris when testing the terminator so rock shards do not pollute the gradient.
- **Closes three test gaps in Fix 3.** First, `fill_gt005 <= 0.25` already passes on round 3 (`drop = 0.1789`, `stress = 0.2118`); measure outer spatial spread (`r_90`, `r_95`, 10 % border fill, `black_lt002`) against the round-3 baseline instead. Second, `tests/check.py` has no ring-path gate from round 3; build one from the tilted core B-band projection. Third, guard tight margins (`calm_vs_drop` SSIM `0.473 >= 0.45`, `max_isolated_shimmer` `0.000875 < 0.001`) and check motion shimmer on `drop` too, since tighter spread raises debris density.
- **Cleans `capture.mjs` alongside `scene.js` in Fix 4.** In `tests/out/capture_report.json`, `computeTimestampP50Ms` already reads `0` on kit v0.7 because `capture.mjs` still polls dead `window.__swarmDebug.computeGpuMs` while `timing.js` drains the pool every frame, and `unlockedLive` omits `passes.compute` and p95 percentiles.
- **Locks unchanged look with a before/after non-regression check.** Snapshot round-3 baseline metrics on `build.png` and on `calm.png` outside the right-limb cut before editing so the four fixes do not drift anything else.

### (2) Rawest material to start from

- **Scene source:** `three/scenes/swarm/{scene.js,materials.js,simulation.js,controls.js}`.
- **Kit v0.7 runtime:** `three/kit/runtime/{kit.js,post.js}` and `three/kit/runtime/post/{timing.js,scaler.js,passes.js}` (not only `API.md`).
- **Existing test harness and round-3 data:** `three/scenes/swarm/tests/{capture.mjs,check.py,controls.test.mjs}` and `three/scenes/swarm/tests/out/{check_report.json,capture_report.json}`.
- **Raw round-3 pixels and layer renders:** `three/scenes/swarm/tests/out/shots/{calm,build,drop,stress,corner_sun1_drop,sun0..sun4}.png` and `three/scenes/swarm/tests/out/layers/prod_*.png`.
- **Contract and history:** `AGENTS.md`, `osc/contract.json`, `three/scenes/swarm/KIT_REQUESTS.md`, `three/scenes/swarm/README.md`, and `three/scenes/swarm/review/round3/verdict.md`.

### (3) Specific methods and tools

- **Layer isolation and camera-ray projection:** capture `?layer=core|atm|ring|debris|dust` and `?value=1` in the shared headless Chrome (`tools/chrome_shared.py`) under `tools/gpu_lock.py`, then project `coreGeo` (`R = 0.996`) and the tilted core B-band (`RING_CORE_IN = 1.47` to `RING_CORE_OUT = 1.74`) to 1080p in Python (`NumPy`/`PIL` via `.venv/bin/python`).
- **Analytical limb extinction for back-side sprites:** apply ray-sphere closest-approach attenuation only behind the planet's limb plane (never to foreground rings) if depth-clipped sprite quads cause the vertical cut, and inspect `coreGeo` segment resolution.
- **Gamma-aware monotonic spherical shading:** replace the bright terminator-edge hump in `coreMat.colorNode` with a monotonic spherical falloff verified after AgX + sRGB across `sun0..sun4` (`?layer=core` and full composite).
- **Rupture-only spread tuning:** tighten only `uRupture`- and shock-driven outer bounds in `simulation.js` (`dRRupture`, `outerKnee`, `vertFeather`, `shockAcc`, `softCapR`, `crustSoftCap`) while leaving `calm`, `build`, and `ringCoreSpineWeight` untouched.
- **WebGPU driver spy and kit v0.7 span telemetry:** audit Frame 1, `?still=1&t=30` (1800 steps), and 1120+ live frames via `window.__gpuSpy` and `window.__kit.post.gpu` in `capture.mjs`, recording `tools/vj_status.py` (`load_1m`, `fps_trustworthy`) with every timing run.

### (4) What, other than you or me, shows the result is right

- **Baseline delta on untouched areas:** `build.png` and `calm.png` outside the right-limb cut keep high SSIM (`>= 0.98`) and unchanged luma/OKLCH against the round-3 baseline.
- **Fix 1 geometry proof:** on `calm` (`?layer=all` and per-layer), the back-ring occlusion edge follows the sphere's analytical circular arc `x_c + sqrt(R^2 - (y - y_c)^2)` with smooth grazing roll-off, dark disc interior (`disc_limb_warm_px == 0`), and sharp foreground rings below `y = 570`.
- **Fix 2 perceptual proof:** on `sun0..sun4` (`?layer=core` and robust strip-median on full composite), horizontal sRGB luma gradient across the terminator stays below a justified ceiling, dayside luma is monotonic toward the sun (no bright terminator ridge), and iso-luma contour `x(y)` curves with `y` whenever the terminator crosses the disc interior (`sun2..sun4`), while `controls.test.mjs` and `/vj/sun_angle` OSC conformance still pass.
- **Fix 3 contraction and ring-path proof:** on `drop` and `stress`, `fill_gt005`, `r_90`/`r_95` radial spread, and 5 % / 10 % border fills drop strictly below round 3 (`0.1789` / `0.2118`, `stress` bottom border `0.048`); `black_lt002` and `pure_black_eq0` rise; projected core B-band spine mean luma clearly exceeds surrounding off-plane debris; `calm_vs_drop` SSIM stays `>= 0.45`; `drop` motion shimmer stays `< 0.001`; Gravity Lattice mix holds or improves.
- **Fix 4 hardware proof:** with all scene-side timing workarounds removed from `scene.js`, driver spy reports zero post-init GPU allocations across Frame 1, state switches, scale switches, and 1120+ live frames; `?still=1&t=30` completes with zero pool overflow or pending map; 600-frame live unlocked runs on kit v0.7 report `passes.compute > 0`, span-based `totalGpuMs` below pass sums, and `post.scale == 1.0`.
- **Independent review:** `shot-reviewer` passes the updated frames on the unchanged rubric `three/scenes/swarm/review/concepts-rubric.md` after this worker finishes.

## Rewritten prompt

# Worker brief: swarm small fix round 4

Repo `bossi3dj` (cwd), branch `integration/presentable`. `three/scenes/swarm/` is the production Planet-slot scene on shared `three/kit` v0.7. It passed round 3 review; make four narrow, root-cause fixes and change nothing else in the look.

## Step 1: Read raw sources and freeze round-3 baselines before editing

Read these primary files first (do not rely on summaries):

1. `AGENTS.md` and `three/kit/API.md`.
2. Raw scene code: `three/scenes/swarm/{scene.js,materials.js,simulation.js,controls.js}`.
3. Raw kit v0.7 timing and startup code: `three/kit/runtime/{kit.js,post.js}` and `three/kit/runtime/post/{timing.js,scaler.js}`.
4. Existing tests, reports, and notes: `three/scenes/swarm/tests/{capture.mjs,check.py,controls.test.mjs}`, `three/scenes/swarm/tests/out/{check_report.json,capture_report.json}`, `three/scenes/swarm/KIT_REQUESTS.md`, `three/scenes/swarm/README.md`, and `three/scenes/swarm/review/round3/verdict.md`.
5. Round-3 baseline PNGs on disk: `three/scenes/swarm/tests/out/shots/{calm,build,drop,stress,corner_sun1_drop,sun0,sun1,sun2,sun3,sun4}.png` and `three/scenes/swarm/tests/out/layers/prod_*.png`.

Before editing any scene code, record a numeric baseline from the existing round-3 PNGs (store reference stats or copies inside `three/scenes/swarm/tests/out/r3_baseline/`):
- `calm` luma profile across `x = 1240..1320, y = 400..540` per layer (`core`, `ring`, `debris`, `dust`) and full composite.
- `drop` and `stress` `fill_gt005`, `black_lt002`, `pure_black_eq0`, 5 % and 10 % border fills, radial quantiles `r_90` and `r_95` of `luma > 0.05` pixels around planet center `(947, 470)`, and projected core B-band spine-to-halo contrast.
- Full-frame `build.png` and masked `calm.png` (excluding `x = 1240..1320, y = 400..540`) to verify non-regression of unchanged regions.

## Step 2: Apply four narrow root-cause fixes

1. **Calm back-ring hard vertical cut (`x ~ 1280, y ~ 430..490`):**
   - Diagnose the exact cause first using per-layer `prod_*.png` renders and the analytical 3D-to-2D projection of `coreGeo` (`R = 0.996`) and `outOfShadow`.
   - Check every candidate: depth-buffer slicing of flat `THREE.Sprite` quads behind `coreMesh`, `coreGeo` silhouette segment faceting, `ringMesh` depth edge, and `outOfShadow` sharpness.
   - Fix the measured root cause so the disc occludes the back ring cleanly along the sphere's true circular silhouette with smooth grazing roll-off and no half-sliced sprite edges.
   - Keep the dark planet disc interior free of bleed (`disc_limb_warm_px == 0` in `calm_crop_streak_free`) and keep foreground rings crossing in front of the disc (`y > 570`) razor-sharp.

2. **Soft curved terminator across all `/vj/sun_angle` values (`0, 0.25, 0.5, 0.75, 1`):**
   - Inspect `?layer=core` on `sun0..sun4` and `corner_sun1_drop` alongside full composites to separate planet surface shading from crust/debris layers.
   - In `materials.js` (`coreMat.colorNode`), fix the perceptual sRGB + AgX cliff caused by `palMid() * terminator * sunForward * 0.055` sitting louder than dayside `palLow() * 0.24` beside `ndots = -0.14` (and check `atmMat`, Tier 2/4 `dayLit`, and `evaluateSunDir` elevation at `sun_angle = 1` if needed).
   - Make the terminator a monotonic, gamma-aware soft curved falloff that follows the 3D sphere at every sun angle, with no bright terminator-edge shelf and no flat vertical split.
   - Preserve `calm.png` (`sun_angle = 0.4`) unchanged, keep `clip = 0`, keep OKLCH `230..290 deg <= 1 %`, and keep `controls.test.mjs` and `/vj/sun_angle` OSC conformance passing.

3. **Pull outer debris spread in at `drop` and `stress` while keeping the ring path readable:**
   - Note that round 3 already sits at `fill_gt005 = 0.1789` (`drop`) and `0.2118` (`stress`), while outer particles scatter across the frame (`stress` bottom 5 % border `0.048`, `pure_black_eq0 = 0.670`).
   - Tighten only `uRupture`- and shock-driven outer dispersion in `simulation.js` (`dRRupture`, `outerKnee`, `vertFeather`, `shockAcc`, `softCapR`, `crustSoftCap`) so outer spread (`r_90`, `r_95`, 5 % and 10 % borders) contracts clearly and dark headroom (`black_lt002`, `pure_black_eq0`, `fill_gt005`) improves strictly over round 3.
   - Leave `calm`, `build`, and `ringCoreSpineWeight` untouched so `calm` and `build` do not drift and the core B-band ring path stays legible inside `drop` and `stress`.
   - Keep `drop` peaking cleanly above `build` (`mean_luma`, `fill_gt005`, `structural_change_ssim` `calm_vs_drop >= 0.45` normal and locked, `resolved_discrete_particles >= 1500`) and keep motion sprite shimmer below `0.001` on both `build` and `drop`.

4. **Remove scene-side timing workarounds for kit v0.7 and update timing telemetry:**
   - Remove all scene-side timestamp workarounds from `scene.js`: `?no_compute_pool_fix=1`, `stillMode` pool reset, manual `backend.trackTimestamp` toggling, `cPool.resolveQueriesAsync()` in `init`, `_stepComputePool()`, and dead `computeGpuMs` / `computeResolvedCount` / `computeOverflowPrevented` debug state.
   - Update `tests/capture.mjs` to stop reading dead `window.__swarmDebug.computeGpuMs` and `?no_compute_pool_fix=1`: read `window.__kit.post.gpu.passes.compute` (p50 and p95), `passes.scene` (p50 and p95), `totalGpuMs` (p50 and p95), and `post.scale` in both `fixed1080` and `unlockedLive`, and audit kit v0.7 directly across Frame 1, `?still=1&t=30` (1800 steps), and 1120+ live frames.
   - Mark all three requests in `KIT_REQUESTS.md` as done on kit v0.7 with exact new measurements, and update `README.md` (kit v0.7, removed workarounds, new span timing table with `load_1m` and `fps_trustworthy`).

## Step 3: Acceptance tests (update `capture.mjs` and `check.py`, iterate until all pass)

1. **Build and unit tests (no GPU lock):**
   - `node three/kit/build.mjs three/scenes/swarm` passes.
   - `node --test three/scenes/swarm/tests/*.test.mjs` passes.

2. **Captures and existing gates (under GPU lock):**
   - Run `python3 tools/gpu_lock.py run --owner scene-planet -- node three/scenes/swarm/tests/capture.mjs all`, then `.venv/bin/python three/scenes/swarm/tests/check.py`.
   - Extend `capture.mjs` to capture `?layer=core` for `sun0..sun4` (for clutter-free terminator measurement) and a 6-frame `drop` motion sequence `drop_motion0..5` (for `drop` shimmer verification).
   - Every existing gate in `check.py` still passes (`webgpu_driver_spy_zero_alloc` with zero post-init GPU allocations after removing the workarounds, determinism bit-exact, luma, borders, `calm_crop_streak_free`, SSIM normal and locked, discrete particles, OKLCH `<= 1 %`, Gravity Lattice two-slot mix, temporal stability, 16-row OSC conformance).

3. **New parametrized gates in `check.py` (with justified thresholds):**
   - **Calm back-ring limb occlusion:** across `x = 1260..1300, y = 430..490` along the back-ring band in `calm.png`, verify no single-column knife-edge jump above a justified threshold, circular limb alignment matching the projected `coreGeo` arc, dark disc interior (`disc_limb_warm_px == 0`), and unattenuated foreground ring below `y = 570`.
   - **Sun-angle terminator (`sun0..sun4` at drop):** on `?layer=core` across `0, 0.25, 0.5, 0.75, 1` (and robust strip-median on full composites), verify horizontal sRGB luma gradient across the terminator stays below a justified ceiling, dayside luma has no bright terminator-edge inversion, and where the terminator crosses the disc interior (`sun2..sun4`) its iso-luma contour `x(y)` curves with `y` instead of forming a straight vertical line.
   - **Drop and stress headroom plus ring path:** on `drop` and `stress`, verify `fill_gt005 <= 0.25` AND strict reduction below round-3 baselines (`0.1789` / `0.2118`), tighter radial spread (`r_90`, `r_95`) and outer 5 % / 10 % border fills, higher `black_lt002` / `pure_black_eq0`, `drop` motion shimmer `< 0.001`, and a new core B-band ring-path legibility gate (projected tilted `RING_CORE_IN..RING_CORE_OUT` band outside disc and umbra has mean luma clearly above the adjacent off-plane debris halo).
   - **Kit v0.7 compute timing and pool health:** verify `passes.compute > 0`, span-based `totalGpuMs` below the sum of stage passes, zero compute pool overflow or pending map on `?still=1&t=30` and 1120 live frames, and zero post-init GPU allocations.
   - **Unchanged-look non-regression:** verify `build.png` and `calm.png` (outside `x = 1240..1320, y = 400..540`) stay faithful to the frozen round-3 baseline (`SSIM >= 0.98`, unchanged palette and focal peak).

4. **GPU benchmark on kit v0.7 (under GPU lock):**
   - Live unlocked, 600 frames per primary state (`calm`, `build`, `drop`, `stress`), plus `tools/vj_status.py` (`load_1m`, `fps_trustworthy`).
   - Report `window.__kit.post.gpu` `totalGpuMs`, `passes.scene`, and `passes.compute` p50 and p95, plus `post.scale` histogram.

5. **Visual inspection:**
   - Inspect your own full-size 1080p PNGs (and layer/value diagnostics) to confirm the four fixes visually and confirm nothing else changed.
   - Do not write or claim a `shot-reviewer` verdict.

## Rules

- Follow `AGENTS.md`.
- **One writer per area:** write only inside `three/scenes/swarm/` (never `concepts/`, `review/`, `tools/`, `runs/`). Never edit `three/kit/`, `three/host/`, `tools/`, `osc/`, or `magic/`.
- **No commits by the worker:** no git commands, no commits, no installs, no network. Write no files outside the repo (no `/tmp` scratch: use `three/scenes/swarm/tests/out/`).
- **GPU lock:** run every capture or benchmark under `python3 tools/gpu_lock.py run --owner scene-planet -- <command>`. Never run two GPU jobs at once.
- **One shared headless Chrome and no windows:** use only `tools/chrome_shared.py`. Never start a browser, `open`, a viewer, `three-host`, Blender, Godot, or Magic. Nothing may open a window.
- **Ports:** never bind udp `9200` to `9202`, `9210`, `9211`, `6454`, `19201`, `19210`, `19211`, or `19222`.

