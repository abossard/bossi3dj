# Swarm (Planet Slot Production Scene)

Production WebGPU and TSL live VJ scene for the Planet slot on `three/kit` v0.5.

A dark obsidian planet with a backlit solar crescent sits inside a 131,072-particle GPU swarm. In calm, particles form crisp Saturnian bands with a clear Cassini division and planetary umbra shadow. In build, outer bands uncoil into two braided 3D logarithmic spiral arms while the ring plane precesses. In drop and stress, outer and shock-excited particles peel into curved 3D Keplerian arcs and tectonic limb streams around a legible core ring spine.

## Modules

- `controls.js`: Pure CPU control and camera/sun shaper. Zero `three` imports, zero DOM access, zero hot-path heap allocations. Steps at fixed `1/120 s` for `30 / 60 / 120 Hz` and `dt = 0.1 s` hitch stability.
- `simulation.js`: WebGPU TSL compute simulation (`131,072` particles, `512` workgroups of `256`). Uses symplectic integration with exact exponential velocity damping and uniform sub-stepping (`1..6`). Splits ring particles into a coherent core B-band spine, Cassini division gap, and curved 3D peel streams with no flat vertical compression wall.
- `materials.js`: Scene graph, TSL materials, and one uniform-driven linear-HDR `grade` hook for `ctx.post`. Renders four procedural debris archetypes (chipped 5-plane rock shards, specular pinpoint glints, velocity-stretched streaks, and depth-softened far grains) with near/mid/far depth separation, deep far-plane dust, and warm twinkle-free stars. Updates `uWorldPerPxAt1` from live `ctx.post.scale` and `camera.fov` every frame.
- `scene.js`: Thin `three/kit` v0.5 entry exporting `{ name: "swarm", init(ctx), update(f), dispose() }`. Pre-compiles compute and render pipelines plus `timestampQueryPool.compute` during `init(ctx)`, and drains compute timestamps non-blockingly on live frames.

## Build, Run, and Test Commands

```bash
# 1. Build production bundle (emits all 17 OSC rows into dist/kit/rows.js)
node three/kit/build.mjs three/scenes/swarm

# 2. Pure CPU unit tests (no GPU lock required)
node --test three/scenes/swarm/tests/controls.test.mjs

# 3. Serve repo root on a free port > 18000 for browser inspection
python3 -m http.server -b 127.0.0.1 18421
# Open http://127.0.0.1:18421/three/scenes/swarm/dist/?replay=/docs/port/osc/show__drowning.jsonl.gz&from=213&still=1&t=8.52
# Diagnostic URL flags: ?layer=core|atm|ring|debris|dust|cities|stars|all, ?value=1, ?lockCam=1

# 4. Headless Chrome WebGPU captures, spy, conformance, audit, and timing (under GPU lock)
python3 tools/gpu_lock.py run --owner scene-planet -- node three/scenes/swarm/tests/capture.mjs all

# 5. Quantitative image, OKLCH, mix, conformance, and temporal verification (no GPU lock required)
python3 three/scenes/swarm/tests/check.py
```

Host integration tests (`python3 three/tests/kit_smoke.py` and `python3 three/tests/kit_conformance.py --scene three/scenes/swarm`) remain for the host/integrator.

## Full 17-Row Signal Table (`osc/contract.json`)

| Address | Kind | Wire | Default | Mechanism | Curve | Attack / Release | Clamp / Guard |
|---|---|---:|---:|---|---|---|---|
| `/vj/level` | float | `0..1` | `0.5` | Drives crescent, corona, debris radiance, agitation, exposure trim, and bloom strength. | Linear into `x / (1 + 0.55x)` | `45 ms / 280 ms` | `[0, 1]`, exposure `[0.76, 1.22]` |
| `/vj/bass` | float | `0..1` | `0` | Drives sub-bass corona swell, radial ring breath, particle heat, and agitation. | Dual fast + breath follower | Fast `35/290 ms`, breath `90/420 ms` | `[0, 1]` |
| `/vj/beat` | float | `0..1` | `0` | Rising edges (`>= 0.45`, re-arms `< 0.30`) launch a radial ring resonance wave and rim glint; held level adds standing ripple. | Edge exponential `exp(-2.1t)` + smooth envelope | `18 ms / 200 ms` | `[0, 1]`, no `f.hits.beat` |
| `/vj/hue` | float | `0..1` | `0` | Rotates the 4-anchor warm cinema palette (champagne gold, amber, vermilion-copper, copper-gold) along shortest unit-circle arc. | Cosine-squared 4-quadrant convex blend | `180 ms` circular | `[0, 1)` wrap; OKLCH `38..90 deg` (`0%` in `230..290 deg`) |
| `/vj/intensity` | float | `0..1` | `0.5` | Scales scene exposure, debris illumination, bloom threshold, and rupture headroom. | `0.28x + 0.52*ss(0.26,0.60,x) + 0.20*ss(0.55,1,x)` | `160 ms / 360 ms` | `[0, 1]`, `clip <= 0.03` |
| `/vj/strobe` | float | `0..1` | `0` | Seizure-safe gated rim/corona specular flash plus bounded non-flashing rim sheen. | `32 ms` peak + `55 ms` decay | Flash gate `>= 340 ms` spacing; sheen `80 / 220 ms` | Strictly `<= 3 flashes / 1.0 s` |
| `/vj/cam` | int | `0..11` | `0` | Hard-cuts across 6 curated cinema camera vantages (`min(cam, 5)`). | Discrete lookup | Immediate | `clamp(round(v), 0, 5)` |
| `/vj/shock` | trigger | `0..1.5` | `0` | Multi-edge `f.hits.shock` spawns up to 4 overlapping planetary/ring shockwaves from curated epicenters. | Expanding ring front `1.26 + 2.10t`, `exp(-1.08t)` | `30 ms` onset / `3.2 s` lifetime | `strength [0.35, 1.5]`, max 4 slots |
| `/vj/takeover` | float | `0..1` | `0.33` | Kit-only control-page arbitration pause (`0..60 s`). | Handled by `three/kit/runtime/controls.js` | Kit-owned | `[0, 1]` |
| `/vj/energy` | float | `0..1` | `0.3` | Scales orbital ring speed, camera drift speed/amplitude, curl swirl, and subtle framing tightness. | Linear | `180 ms / 380 ms` | `[0, 1]`, distance trim `+-3%` |
| `/vj/hit` | trigger | `0..1` | `0` | Multi-edge `f.hits.hit` injects wide-angle FOV kick, orbital speed surge, and warm specular spark. | Additive impulse + `exp(-t / 0.36)` | Immediate / `360 ms` | `hitEnv [0, 1.5]`, FOV kick `<= 5.5 deg` |
| `/vj/build` | float | `0..1` | `0` | Uncoils 2-arm braided spiral waves and precesses the ring plane; combines cleanly with audio agitation when zero. | `max(audioBuild, 0.96*build)` | `180 ms / 420 ms` | `[0, 1]` |
| `/vj/breakdown` | float | `0..1` | `0` | Damps agitation/rupture, widens Cassini division gap, pulls camera slightly wider, dims exposure, and reveals far dust/stars. | Linear | `220 ms / 450 ms` | `[0, 1]` |
| `/vj/drop` | trigger | `0..1` | `0` | Multi-edge `f.hits.drop` launches rupture shockwaves and a decaying drop impulse envelope. | Shockwave + `exp(-t / 1.45)` | Immediate / `1.45 s` | `dropImpulse [0, 1.4]` |
| `/vj/drop_env` | float | `0..1` | `0` | Sustains curved 3D outer debris peel arcs, ring precession, and hot crest embers over the 6 s fade. | Linear into `rupture` | `50 ms / 450 ms` | `[0, 1]`, `rupture [0, 1.35]` |
| `/vj/orbit` | float | `0..1` | `0.35` | Glides camera from close ring skim (`0`) to whole planet and rings (`1`), composing cleanly with `/vj/cam`. | Piecewise around `0.35` (`0.68x..1.48x` distance) | `140 ms / 220 ms` | `dist >= 3.05`, near-camera fade `0.55..1.35`, sprite cap `<= 15 px` |
| `/vj/sun_angle` | float | `0..1` | `0.4` | Rotates world sun from thin backlit eclipse (`0`, `-158 deg`) through default (`0.4`, `-128 deg`) to wide lit side (`1`, `-71 deg`). | Linear azimuth; synced to `uSunDirView` | `140 ms / 220 ms` | Forward clip guard keeps `clip = 0.0` |

## Root-Cause Defect Fixes (Round 2 -> Production)

1. **Ring hero and stress clarity**: Removed `yRaw / (1 + 1.25 * abs(yRaw))` flat slab compression. Split ring particles into a core B-band spine (`peelWeight ~ 0.14`) and outer curved 3D peel arcs with heavy-tailed vertical feathering (`pow(seed, 2.05)`) and preserved Cassini gap. Replaced aggressive vertex Reinhard squashing with luminance-proportional HDR headroom and high-contrast copper-gold stress anchors.
2. **Particle shape and depth hierarchy**: Replaced the uniform 3-lobe contour with four immutable per-particle procedural archetypes (5-plane beveled rock shards, smooth specular glints, velocity-stretched streaks, and soft far grains) plus continuous view-depth softening and Nyquist-bandlimited sizing (`max_isolated_shimmer = 0.000875`, `lap_ratio = 1.068`).
3. **Calm right-limb streaks and far depth**: Depth-occluded layer isolation on calm crop `x = 1180..1320, y = 360..680` proved legacy Tier 5 cities produced `721` warm pixels (`max_luma = 0.7356`) on the dark right planet limb while all other layers contributed `0`. Replaced Tier 5 with a subtle behind-planet far-plane deep dust veil (`0` warm pixels on the dark right limb, `max_luma = 0.0036`) alongside warm twinkle-free cone-filtered stars.

## GPU Timing Reconciliation and TBDR Notes

Measured in headless Chrome WebGPU (`three/scenes/swarm/tests/out/capture_report.json`) across 600 live frames per primary state after 60-frame DVFS warm-up. Machine status during run: `load_1m = 38.8 -> 23.8`, `fps_trustworthy = false` (provisional under background load; re-verify on an idle machine for authoritative show margins).

### Fixed 1080p (`?fixed=1`, `scale = 1.0`, 600 live frames)

| State | Frame interval p50 (ms) | `onSubmittedWorkDone` wall p50 / p95 (ms) | `passes.scene` p50 / p95 (ms) | `compute` timestamp p50 (ms) | True Scene + Compute (ms) | `passes.bloom` p50 (ms, TBDR sum) | `timing.js` `totalGpuMs` p50 (ms, TBDR sum) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `calm` | `16.6` | `6.8 / 8.6` | `3.335 / 3.864` | `0.125` | **`3.460`** | `23.633` | `32.538` |
| `build` | `16.7` | `6.6 / 8.5` | `3.195 / 3.716` | `0.124` | **`3.319`** | `22.685` | `30.889` |
| `drop` | `16.7` | `6.6 / 8.7` | `3.224 / 3.615` | `0.126` | **`3.350`** | `21.950` | `30.188` |
| `stress` | `16.6` | `6.5 / 8.5` | `3.161 / 3.410` | `0.126` | **`3.287`** | `21.417` | `29.409` |

Isolated compute `onSubmittedWorkDone()` wall clock (30 dispatches): `0.5 to 0.8 ms` p50 (dominated by Chromium queue IPC wake; hardware GPU execution is `0.125 ms`).

### Why `timing.js` Overcounts on Apple Silicon TBDR

As established by hardware `MTLCounterSampleBuffer` cross-checks in `docs/port/kit-gpu-notes.md`, Apple Silicon TBDR overlaps vertex stages across render passes within one command submission. Each pass's `endOfFragment - startOfVertex` span therefore includes earlier overlapping work. `three/kit/runtime/post/timing.js` sums all 12 render passes linearly (`1` scene + `9` bloom + `1` composite + `1` output), turning `~2.5 ms` per overlapping pass into `21.4..23.6 ms` for `passes.bloom` alone and `29.4..32.5 ms` for `totalGpuMs`. Meanwhile, `onSubmittedWorkDone()` proves the entire frame (JS + compute + 4x MSAA scene + 9-pass bloom + composite + FXAA + Chromium GPU IPC) finishes in `6.5..6.8 ms` p50, and true hardware `scene + compute` cost is `3.29..3.46 ms` (inside the `4..5 ms` live Syphon IPC target, holding `16.6..16.7 ms` 60 Hz cadence).

### Unlocked Live Scaler Behavior (No `?fixed=1`, 600 frames)

Because `timing.js` feeds its inflated `32..36 ms` sum into `scaler.js` against the default `8.0 ms` GPU budget, `window.__kit.post.scale` drops to its `0.75` floor within 5 frames and stays pinned at `0.75` for `595..600 / 600` frames across all four states (`calm: 36.55 ms`, `build: 36.48 ms`, `drop: 33.74 ms`, `stress: 32.14 ms`). Dropping below `1.0` adds a 13th pass (`aa` + `upscale`), making `timing.js`'s sum even higher (`+4 ms`) so recovery is impossible until `timing.js` stops summing overlapping TBDR passes. Exact details and reproducers are logged in `KIT_REQUESTS.md`.

## Verification Results Summary

- Pure CPU tests (`node --test three/scenes/swarm/tests/controls.test.mjs`): `22 / 22` passed.
- Quantitative gates (`python3 three/scenes/swarm/tests/check.py`): `13 / 13` passed.
  - WebGPU driver spy: `backend = webgpu`, `0` console/GPU errors, `0` `device.lost`, `0` post-init `createTexture`, `createBuffer`, `createComputePipeline`, `createRenderPipeline`, or `createShaderModule` calls across state and scale transitions.
  - Luma and black floor: `calm = 0.0211 < build = 0.0283 < drop = 0.0528` (`stress = 0.0626`), `clip = 0.0` everywhere, `pure_black_eq0 = 67%..87%`, `black_lt002 = 75%..90%`, four 5% borders `<= 0.048`.
  - Structural change (mean-matched `1 - SSIM`): normal `0.325` calm/build, `0.473` calm/drop; camera-locked `0.315` calm/build, `0.475` calm/drop; `synthetic_sim` `0.479` breakdown/build, `0.570` breakdown/drop.
  - Discrete particles (`>= 2 px` blobs): `2,886` in build, `5,925` in drop, `7,376` in stress (`<= 16` speckle rejected).
  - Warm OKLCH invariant (`230..290 deg`): `0.000%` across all states, 8-step `/vj/hue`, and 5-step `/vj/sun_angle`.
  - Two-slot mix vs Gravity Lattice (`idle_cam1`, `drop_cam1`): `hue_overlap = 0.0`, `fade_clip = 0.0`, `add_clip = 0.0004..0.0010`.
  - 16-row OSC conformance: `16 / 16` scene rows pass (plus `/vj/takeover` kit-only).
  - Determinism: bit-exact `drop` SHA-256 match across fresh tabs (`cd25c97391b4...`).
