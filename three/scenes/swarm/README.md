# Swarm (Planet Slot Production Scene)

Production WebGPU and TSL live VJ scene for the Planet slot on `three/kit` v0.7.

A dark obsidian planet with a backlit solar crescent sits inside a 131,072-particle GPU swarm. In calm, particles form crisp Saturnian bands with a clear Cassini division and planetary umbra shadow. In build, outer bands uncoil into two braided 3D logarithmic spiral arms while the ring plane precesses. In drop and stress, outer and shock-excited particles peel into curved 3D Keplerian arcs and tectonic limb streams around a legible core ring spine.

## Modules

- `controls.js`: Pure CPU control and camera/sun shaper. Zero `three` imports, zero DOM access, zero hot-path heap allocations. Steps at fixed `1/120 s` for `30 / 60 / 120 Hz` and `dt = 0.1 s` hitch stability.
- `simulation.js`: WebGPU TSL compute simulation (`131,072` particles, `512` workgroups of `256`). Uses symplectic integration with exact exponential velocity damping and uniform sub-stepping (`1..6`). Splits ring particles into a coherent core B-band spine, Cassini division gap, and curved 3D peel streams with compact rupture headroom and no flat vertical compression wall.
- `materials.js`: Scene graph, TSL materials, and one uniform-driven linear-HDR `grade` hook for `ctx.post`. Renders a high-resolution obsidian planet (`160x112` sphere) with a monotonic gamma-aware curved terminator across `/vj/sun_angle`, analytical grazing-limb occlusion for back-ring sprites and veil, four procedural debris archetypes with velocity-adaptive anti-shimmer, deep far-plane dust, and warm twinkle-free stars. Updates `uWorldPerPxAt1` from live `ctx.post.scale` and `camera.fov` every frame.
- `scene.js`: Thin `three/kit` v0.7 entry exporting `{ name: "swarm", init(ctx), update(f), dispose() }`. Pre-compiles compute and render pipelines during `init(ctx)` and relies directly on `three/kit` v0.7 for GPU timestamp tracking, compute pool draining, and span timing (all v0.5 scene-side timing workarounds removed).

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

## Root-Cause Defect Fixes (Round 2 -> Round 4)

1. **Ring hero and stress clarity (Round 3):** Removed `yRaw / (1 + 1.25 * abs(yRaw))` flat slab compression. Split ring particles into a core B-band spine (`peelWeight ~ 0.14`) and outer curved 3D peel arcs with heavy-tailed vertical feathering and preserved Cassini gap.
2. **Particle shape, depth hierarchy, and calm right-limb streaks (Round 3):** Replaced the uniform contour with four immutable procedural debris archetypes, depth softening, and behind-planet far-plane dust (`0` warm pixels on the dark right planet limb).
3. **Calm back-ring hard vertical cut (Round 4):** Diagnosed hardware depth-buffer guillotining of flat back-ring sprite quads against the `96x64` `coreGeo` sphere at `x = 1279..1280`. Increased `coreGeo` to `160x112` and added analytical spherical grazing-limb occlusion (`planetLimbOcclusion`) for back-hemisphere ring geometry (`dot(pos, rayDir) > 0`), reducing peak column jump across `y = 430..490` from `0.0543` to `0.0164` while keeping `disc_limb_warm_px = 0` and foreground rings below `y = 570` untouched (`mad = 0.00002`).
4. **Soft curved terminator across `/vj/sun_angle` (Round 4):** Removed the non-monotonic `palMid() * terminator * sunForward * 0.055` bright shelf in `coreMat.colorNode`, replaced dayside shading with a strictly monotonic gamma-aware wrap (`pow(smoothstep(-0.22, 0.94, ndots), 2.5)`), and elevated `evaluateSunDir` smoothly above `sun_angle = 0.4` (leaving `calm` at `0.4` unchanged). Eliminated the terminator shelf (`0.0000` rise on `?layer=core`) and restored 3D spherical curvature (`iso_sagitta = 85.2 px` at `0.5`, `44.2 px` at `0.75`, `26.2 px` at `1.0`).
5. **Drop and stress headroom, ring-path legibility, and drop shimmer (Round 4):** Tightened `uRupture`- and shock-driven outer dispersion (`dRRupture`, `outerKnee`, `softCapR`, `crustSoftCap`, saturating `rupDisp`) and trimmed diffuse off-plane peel dust in `drop`/`stress`, contracting `r_90` / `r_95` by `28..43 px`, cutting `stress` bottom 5% border from `0.0480` to `0.0204` and `drop` right 5% border from `0.0167` to `0.0007`, and preserving strong core B-band spine-to-halo contrast (`3.065` in `drop`, `2.799` in `stress`). Added rupture-gated velocity-adaptive anti-shimmer so both `build` (`0.000820`) and `drop` (`0.000944`) stay below `0.001`.
6. **Native `three/kit` v0.7 timing (Round 4):** Removed all scene-side compute timestamp pool workarounds (`?no_compute_pool_fix=1`, `stillMode` pool reset, manual `trackTimestamp` toggling, `_stepComputePool()`).

## GPU Timing on `three/kit` v0.7 (Span-Based TBDR Measurements)

Measured in headless Chrome WebGPU (`three/scenes/swarm/tests/out/capture_report.json`) across 600 live frames per primary state after 60-frame DVFS warm-up. Machine status during run: `load_1m = 36.0 -> 45.6`, `fps_trustworthy = false` (provisional under background load; re-verify on an idle machine for authoritative show margins).

### Fixed 1080p (`?fixed=1`, `scale = 1.0`, 600 live frames)

| State | Frame interval p50 (ms) | `onSubmittedWorkDone` wall p50 / p95 (ms) | `totalGpuMs` span p50 / p95 (ms) | `passes.scene` p50 / p95 (ms) | `passes.compute` p50 / p95 (ms) | `passes.bloom` p50 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| `calm` | `16.7` | `7.0 / 8.6` | `5.067 / 6.501` | `3.553 / 4.083` | `0.128 / 0.156` | `4.146` |
| `build` | `16.7` | `6.9 / 8.9` | `5.150 / 6.862` | `3.473 / 4.044` | `0.128 / 0.171` | `4.073` |
| `drop` | `16.7` | `7.1 / 9.9` | `5.097 / 7.327` | `3.492 / 3.978` | `0.142 / 0.217` | `4.081` |
| `stress` | `16.6` | `6.9 / 9.3` | `5.067 / 6.993` | `3.475 / 3.831` | `0.128 / 0.182` | `3.979` |

### Unlocked Live Scaler (No `?fixed=1`, 600 live frames)

| State | `totalGpuMs` span p50 / p95 (ms) | `passes.scene` p50 / p95 (ms) | `passes.compute` p50 / p95 (ms) | `passes.bloom` p50 (ms) | `post.scale` histogram (600 frames) |
|---|---:|---:|---:|---:|---|
| `calm` | `4.997 / 6.570` | `3.540 / 4.128` | `0.146 / 0.187` | `4.121` | `1.0: 600` (`0` transitions) |
| `build` | `5.166 / 6.846` | `3.462 / 3.996` | `0.146 / 0.201` | `4.063` | `1.0: 600` (`0` transitions) |
| `drop` | `5.037 / 7.092` | `3.450 / 3.938` | `0.160 / 0.234` | `4.039` | `1.0: 600` (`0` transitions) |
| `stress` | `5.117 / 6.778` | `3.497 / 3.968` | `0.142 / 0.205` | `4.061` | `1.0: 600` (`0` transitions) |

Isolated compute `onSubmittedWorkDone()` wall clock (30 dispatches): `0.5 to 0.7 ms` p50 (hardware `passes.compute` GPU execution is `0.128..0.160 ms`).

## Verification Results Summary

- Pure CPU tests (`node --test three/scenes/swarm/tests/controls.test.mjs`): `22 / 22` passed.
- Quantitative gates (`python3 three/scenes/swarm/tests/check.py`): `18 / 18` passed.
  - WebGPU driver spy: `backend = webgpu`, `0` console/GPU errors, `0` `device.lost`, `0` post-init `createTexture`, `createBuffer`, `createComputePipeline`, `createRenderPipeline`, or `createShaderModule` calls across state transitions, dynamic scale switches, Frame 1, and 1120 live frames (with zero scene-side timing workarounds).
  - Kit v0.7 compute timing & pool health: `?still=1&t=30` (`1800` updates) leaves `computeQueryIndex = 0`, `poolPending = false`, `poolMapState = "unmapped"`; `1120` live frames hold `maxQueryIdx = 0`, `resolvedCount = 1131`, `passes.compute = 0.1265 ms`, `totalGpuMs = 4.9818 ms < stageSum = 13.6204 ms`.
  - Luma and black floor: `calm = 0.0212 < build = 0.0285 < drop = 0.0503` (`stress = 0.0588`), `clip = 0.0` everywhere, `pure_black_eq0 = 67.2%..86.6%`, `black_lt002 = 76.5%..90.5%`, four 5% borders `<= 0.0204`.
  - Calm back-ring limb occlusion: `max_col_mean_dx = 0.0164` (down from `0.0543`), `disc_limb_warm_px = 0`, foreground ring `y = 570..700` unchanged (`mad = 0.00002`).
  - Sun-angle terminator (`sun0..sun4` `?layer=core` + composites): `0.0000` shelf inversion, `max_drop <= 0.0036 / px`, curved iso-luma sagitta `85.2 px` (`sun2`), `44.2 px` (`sun3`), `26.2 px` (`sun4`).
  - Drop/stress headroom & ring path: `drop fill = 0.1740` (`< 0.1789`), `r_90/r_95 = 689.3/746.5`, `spine/halo = 3.065`; `stress fill = 0.2046` (`< 0.2118`), `r_90/r_95 = 696.2/742.3`, `spine/halo = 2.799`; `drop` motion shimmer `0.000944 < 0.001` (`build` `0.000820 < 0.001`).
  - Unchanged-look non-regression vs frozen Round-3 baseline: `build.png` `SSIM = 0.9968`, masked `calm.png` `SSIM = 0.9992`, `0.0 deg` hue delta.
  - Structural change (mean-matched `1 - SSIM`): normal `0.3245` calm/build, `0.4504` calm/drop; camera-locked `0.3139` calm/build, `0.4553` calm/drop; `synthetic_sim` `0.4734` breakdown/build, `0.5488` breakdown/drop.
  - Discrete particles (`>= 2 px` blobs): `2,734` in build, `4,136` in drop, `4,727` in stress (`<= 10` speckle rejected).
  - Warm OKLCH invariant (`230..290 deg`): `0.000%` across all states, 8-step `/vj/hue`, and 5-step `/vj/sun_angle`.
  - Two-slot mix vs Gravity Lattice (`idle_cam1`, `drop_cam1`): `hue_overlap = 0.0`, `fade_clip = 0.0`, `add_clip = 0.0004..0.0009`.
  - 16-row OSC conformance: `16 / 16` scene rows pass (plus `/vj/takeover` kit-only).
  - Determinism: bit-exact `drop` SHA-256 match across fresh tabs (`4b4731b21f84...`).
