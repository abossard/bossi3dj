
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

