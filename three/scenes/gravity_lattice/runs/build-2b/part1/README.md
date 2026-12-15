# Gravity Lattice

Production WebGPU and TSL live VJ scene for the Colossus slot on `three/kit` (v0.4).

Two monumental towers of instanced volcanic basalt and blackened steel slabs frame a true black chasm. One razor-thin cobalt-indigo light plane (post-AgX OKLCH hue near 264 deg) slices the gap. At build, structural tiers shear into cantilevered blocks. At drop, slabs detach from real tower slots, tumble under architectural gravity with cleaved basalt shards and beam-lit dust, and re-stack with damped mass settling.

## Architecture

- `control.js`: Pure control and physics core with no `three.js` imports and zero per-frame heap allocations. Steps at a fixed `1/120 s` internal substep for exact 30/60/120 fps trajectory invariance, accumulates multi-edge trigger bursts, drives incommensurate slow autonomous idle, and clamps strobe output to a seizure-safe ceiling (at most 3 flashes per sliding 1.0 s window and at most 2 frames near peak white).
- `geometry.js`: Four low-poly bevelled architectural slab profiles (`SteppedBasaltSlab`, `FlangedSteelRib`, `CantileverNotchBlock`, `SplitPillarBlock`) with explicit split chamfer normals, packed `aSurfaceMask` (`bevelMask`, `creviceAO`, `edgeWear`), recessed dark inner structural spines for real excavated voids, 24-facet irregular cleaved basalt shards, fine beam-corridor rock dust motes, and the 3D datum blade mesh.
- `textures.js`: Deterministic `512x512` seamless hardware-mipmapped (`8x` anisotropic) PBR `DataTexture` maps for stratified quarry basalt and directional brushed blackened steel, including Sobel tangent-space normals and calibrated roughness channels.
- `shaders.js`: Unified WebGPU TSL PBR shader with calibrated dielectric basalt (`F0 = 0.04`, matte roughness `0.48..0.96`) against forged blackened steel (near-zero diffuse, directional brushed gunmetal `F0`, burnished chamfer wear), Lagarde rough-surface Fresnel attenuation, analytic closest-point datum ribbon lighting anchored to the live blade (`z in [-36, -24] m`), `fwidth` geometric plus Toksvig normal-map specular AA, pixel-footprint-clamped datum width (`>= 1.5 px` with energy-conserving distance fade), GPU-only collapse kinematics, and `?value=1` linear greyscale mode (no bloom, no grade).
- `scene.js`: Thin `three/kit` entry wiring `control.js`, `geometry.js`, `textures.js`, `shaders.js`, `ctx.post`, camera updates, and `renderer.compileAsync` warm-up across all scene materials.

## Focal Character Rationale

Blind concept review (`review/r2-verdict.json`) passed Gravity Lattice but noted that the scene had no focal character beyond architecture. Adding a humanoid or curved creature would conflict with the rectilinear brutalist silhouette and overlap the Planet slot's organic, high-chroma identity.

Instead, the **tectonic datum plane** serves as the active focal character:

- It acts as an optical shear fault between the towers: poised and razor-thin at idle, thickening with ionized edge energy under `shear` and `build`, surging vertically on `drop` ignition, and launching the travelling collapse wave outward across eight elevation bands.
- It leaves a decaying cobalt phosphorescent wake on tower strata it sweeps past, giving the seam physical memory and directional motion even in a still frame.
- It physically sears chasm-facing basalt and blackened steel edges while keeping the central chasm and outer flanks true black (`p1 = 0`, `p5 = 0`) and confining chromatic energy near OKLCH hue 264 deg, clear of Planet's cyan (200 to 230 deg), green, and magenta footprint.

## Controls

All 15 core rows and 6 `gravity_lattice` scene rows come directly from `osc/contract.json`. The scene owns no music logic and never re-derives scene rows from `build` or `drop`; it adds inertia, attack/decay, and physical response only. Missing or zero scene rows (such as core-only recordings like `show__drowning.jsonl.gz`) keep contract defaults and respond cleanly to core energy, bass, beat, and shock triggers.

### Core Rows

| Row | Wire | On-screen effect |
|---|---|---|
| `/vj/level` | float 0..1 | Modulates raking key and canyon counter illumination balance and slow camera zoom depth. |
| `/vj/bass` | float 0..1 | Drives sub-bass slab micro-tremor, datum ripple excitation, and canyon counter fill. |
| `/vj/beat` | float 0..1 | Pulses datum radiance and subtle worn-chamfer steel rim glint on each beat. |
| `/vj/hue` | float 0..1 | Circular unwrapped bounded trim (`+-4 deg`) around post-AgX OKLCH 264 deg cobalt-indigo. |
| `/vj/intensity` | float 0..1 | Scales overall key, datum radiance, and `ctx.post.exposure` within whiteout-safe bounds (`0.80..1.18`). |
| `/vj/strobe` | float 0..1 | Specular bevel and datum glint strictly gated to `<= 3 flashes/s` (1.0 s sliding window) and `<= 2` peak frames. |
| `/vj/energy` | float 0..1 | Scales autonomous camera sway amplitude from a slow wide glide to tighter dynamic drift. |
| `/vj/hit` | trigger 0..1 | Momentary wide-angle FOV kick (`+3.2 deg`, clamped `<= 6 deg`) and datum ripple spark; multi-edge impulses accumulate. |
| `/vj/shock` | trigger 0..1.5 | Camera spring-mass recoil, datum ripple, and (for heavy shocks `>= 0.88`) a radial seismic collapse wave; multi-edge impulses accumulate. |
| `/vj/cam` | int 0..11 | Hard-cuts to shot `min(cam, 3)` across the 4 curated camera angles. |
| `/vj/takeover` | float 0..1 | Handled by `three/kit` arbitration (0..60 s performer control window). |
| `/vj/build` | float 0..1 | Raises datum ripple frequency and shear-seam charge tension without driving `shear` directly. |
| `/vj/breakdown` | float 0..1 | Calms camera sway amplitude and deepens shadow poise without overriding scene rows. |
| `/vj/drop` | trigger 0..1 | Launches the travelling collapse wave from `datumY` across 8 elevation bands and kicks the upward datum surge; multi-edge impulses accumulate. |
| `/vj/drop_env` | float 0..1 | Sustains post-drop beam dust release and elevated contrast across the 6 s fade window. |

### Scene Rows (`gravity_lattice`)

| Row | Wire | On-screen effect |
|---|---|---|
| `/vj/shear` | float 0..1 | Drives slow heavy cantilevered horizontal and vertical bay-layer stepping across both towers. |
| `/vj/collapse` | float 0..1 | Controls per-band slab release depth, excavated tower voids, shard eruption, and damped re-stacking. |
| `/vj/datum` | float 0..1 | Sweeps the cobalt datum plane vertically from `-22 m` to `+96 m` through a critically damped gantry spring (smoothing sparse 1.4 Hz Magic updates). |
| `/vj/glow` | float 0..1 | Controls datum core gain, analytic cobalt bounce on inner walls, beam dust brightness, and restrained bloom strength. |
| `/vj/key` | float 0..1 | Swings the raking key light azimuth smoothly from grazing left (`0`) to grazing right (`1`). |
| `/vj/cam_speed` | float 0..1 | Controls integration speed of the incommensurate autonomous drift harmonics. |

## Camera Shots (`min(cam, 3)`)

- **Shot 0 (`cam = 0`)**: Worm's-eye view straight up the pitch-black chasm (`y = -64 m`, `z = +48 m`, FOV 54 deg) with dramatic three-point vertical convergence.
- **Shot 1 (`cam = 1`)**: Low three-quarter view along the right tower (`x = -12.8 m`, `y = -42 m`, `z = +40 m`, FOV 50 deg) with a steep diagonal chasm and rolling horizon.
- **Shot 2 (`cam = 2`)**: Architectural close-up tracking `datumY` (`y = datumY - 21 m`, `z = +34 m`, 22 deg upward tilt, FOV 44 deg) focused tightly on the datum seam biting into opposing carved basalt and brushed steel slab edges.
- **Shot 3 (`cam = 3`)**: High overhead view plunging down into the abyss (`y = +148 m`, `z = +26 m`, FOV 52 deg) with dark faded upper cliffs framing the deep cobalt datum blade.

## GPU Budget and Performance

- Active geometry: `12,286` instanced structural slabs across 4 bevelled profiles (`4` draw calls), `1,542` cleaved basalt shards (`1` draw call), `1,965` beam-corridor dust motes (`1` draw call), and `1` datum blade mesh (`7` scene draw calls total; zero per-slab CPU loops).
- All materials stay mounted in the scene graph from frame 0 and pre-compile at init via `renderer.compileAsync` plus kit scale-slot warm-up, preventing compile stalls on the first drop or first camera cut.
- Scene pass target: `<= ~4 ms` GPU at chosen internal scale (`0.875`, 4x MSAA memoryless HDR via `three/kit` v0.4). Measured indicative timings on Apple Silicon under shared-machine load: scene pass median `2.056 ms`, first cut `1.421 ms`, uncontended drop stills `1.17 ms` (`drop_cam0`, `strip_03`), contended `p95 = 6.746 ms` and `firstDrop = 6.466 ms` during a `72.1 ms` total-frame shared-GPU spike.

## Commands

Run from repo root:

```bash
# 1. Pure control core unit and full-recording replay tests
node --test three/scenes/gravity_lattice/tests/*.test.mjs

# 2. Build production bundle into three/scenes/gravity_lattice/dist/
node three/kit/build.mjs three/scenes/gravity_lattice

# 3. Capture 20 beauty stills, 20 value stills, 12-frame drop strip, and GPU timings (headless shared Chrome)
node three/scenes/gravity_lattice/tools/capture.mjs

# 4. Run quantitative forensics (luma, OKLCH hue/chroma, Planet additive mix, structural deltas, strip shimmer) and build 480 px contact sheets
.venv/bin/python three/scenes/gravity_lattice/tools/check.py
```

Clean value-pass preview URL query: append `&value=1` to any `?replay=...&still=1&t=...` URL.
