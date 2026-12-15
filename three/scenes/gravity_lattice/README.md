# Gravity Lattice

Production WebGPU and TSL live VJ scene (build 2) for the Colossus slot on `three/kit` (v0.5).

Two monumental towers built on a 70/20/10 architectural scale hierarchy frame a true-black chasm. One living cobalt-indigo interference datum plane (post-AgX OKLCH hue near 264 deg) slices the gap. At `build`, structural floor bands slide into long cantilevers and open deep voids. At `breakdown`, slabs float in slow suspended drift while the datum seam splits and flickers. At `drop`, outer cantilevers and large rigid multi-slab clusters shear loose in 12 staggered waves, tumble under weighty gravity, shatter into angular stone and steel rubble with datum-lit dust, and slowly climb back into half-empty tower bands.

## Architecture

- `control.js`: Pure deterministic control and kinematic core with zero `three.js` imports, zero per-frame heap allocations, and zero state-name branching. Steps at `1/120 s` for exact 30/60/120 fps invariance. Models orthogonal control axes, fracture yield hysteresis, sub-yield mid-air suspension, 12 staggered ballistic calving waves (`0.35..1.13 rad/s` tumble), impact shatter bloom, dust excitation, slow re-assembly, and seizure-safe strobe gating (`<= 3` flashes per 1.0 s window, `<= 2` peak frames).
- `geometry.js`: Fixed-capacity watertight 70/20/10 geometry pools (`<= 8` vertex buffers each):
  - `MonolithMegaslab` (70% primary massing) and distant silhouette pylons.
  - `MachinedSteelSpine` (vertical H-beam columns, recessed cavity core spines, and horizontal belt girders).
  - `CantileverFloorDeck` (20% secondary massing on even story bands).
  - `RigidClusterAssembly` (20% secondary massing: sculpted 5-slab breakaway clusters on odd story bands).
  - `FineCladdingModule` (10% tertiary scale detail on megaslabs and cantilever undersides).
  - `FracturedShardGeometry` (24-facet cleaved stone and steel shear-spall and impact rubble shards), `ChasmDust` billboards, and the 3D living `DatumSheet` (primary, deep echo, and Cam 3 horizontal abyss sheet).
  - Exports CPU kinematic evaluators (`evaluateSlabTransform`, `evaluateShardTransform`, `evaluateDustTransform`) and `computeGeometryBudget()` mirroring the GPU vertex equations 1:1.
- `textures.js`: Seamless `512x512` hardware-mipmapped (`8x` anisotropic) RGBA8 PBR `DataTexture` maps (`2.67 MB` total with mipmaps) separating matte quarry basalt (`roughness 0.64..0.97`) from low-roughness brushed blackened steel (`roughness 0.14..0.38`).
- `shaders.js`: Unified WebGPU TSL PBR shader with `>= 4:1` directional key-to-shadow contrast, zero ambient black-floor lift, one shared analytical datum-intersection lighting chunk across all solid tiers, falling clusters, shards, and dust, living modulated interference/scan datum sheet, geometric `fwidth` plus Toksvig specular AA, and `?value=1` linear greyscale mode.
- `scene.js`: Thin `three/kit` entry wiring `control.js`, `geometry.js`, `textures.js`, `shaders.js`, `ctx.post`, singularity-safe Cam 3 top-down orientation, and pre-frame-0 `renderer.compileAsync` pipeline warm-up.

## Focal Character Rationale

The **living tectonic datum sheet** serves as the active focal character without introducing organic forms that conflict with the Planet slot:

- In `idle`, multi-harmonic standing interference waves, traveling scan pulses, and energetic cliff-bite flares keep the seam alive across the chasm.
- In `build`, shear tension energizes the seam while cantilevered floor bands slide outward and open deep shadow voids.
- In `breakdown`, the sheet splits visibly into two dimmed, gently flickering parallel interference planes with phase shimmer between them.
- In `drop`, the seam carves through falling rigid clusters, angular shards, and chasm dust while a horizontal abyss scan sheet anchors the focal center of Cam 3.

## Controls

All 15 core rows and 6 `gravity_lattice` scene rows come directly from `osc/contract.json`. Continuous controls stay `0..1` on the wire; the scene owns no music logic and never re-derives scene rows from `build` or `drop`.

### Core Rows

| Row | Wire | On-screen effect |
|---|---|---|
| `/vj/level` | float 0..1 | Modulates raking key and canyon counter illumination balance and slow camera zoom depth. |
| `/vj/bass` | float 0..1 | Shows low-frequency weight: shudders tower slabs with fast vertical offsets (largest near the datum seam, damped away), lifts mineral dust into the datum beam, thickens the seam, and lifts lower canyon counter-light. |
| `/vj/beat` | float 0..1 | Sends a fast pulse outward along the datum plane and flashes lit slab edges and chamfers (attack < 30 ms, decay 150 to 250 ms), never flashing full-frame white. |
| `/vj/hue` | float 0..1 | Rotates cobalt monotonically inside OKLCH hue 245 to 285 deg (AgX-compensated at both low and high glow) and shifts the key light from cold steel to warm sodium-grey while keeping stone low-chroma. |
| `/vj/intensity` | float 0..1 | Scales key, datum radiance, and `ctx.post.exposure` within whiteout-safe bounds (`0.82..1.18`). |
| `/vj/strobe` | float 0..1 | Specular chamfer glint strictly gated to `<= 3 flashes/s` (1.0 s window) and `<= 2` peak frames. |
| `/vj/energy` | float 0..1 | Scales autonomous camera drift amplitude from a slow wide glide to tighter dynamic motion. |
| `/vj/hit` | trigger 0..1 | Momentary FOV kick (`+3.0 deg`, clamped `<= 5.5 deg`) and datum ripple spark; multi-edge impulses accumulate. |
| `/vj/shock` | trigger 0..1.5 | Camera spring-mass recoil, datum ripple, and (for heavy shocks `>= 0.88`) staggered calving ignition. |
| `/vj/cam` | int 0..11 | Hard-cuts to shot `min(cam, 3)` across the 4 curated camera angles. |
| `/vj/takeover` | float 0..1 | Handled by `three/kit` arbitration (0..60 s performer control window). |
| `/vj/build` | float 0..1 | Raises datum scan speed and ripple frequency without driving `shear` directly. |
| `/vj/breakdown` | float 0..1 | Drives poised mid-air suspension, datum twin-plane split, and slow optical dimming/flicker. |
| `/vj/drop` | trigger 0..1 | Arms the 12-wave staggered ballistic calving cascade, upward datum recoil, and dust excitation. |
| `/vj/drop_env` | float 0..1 | Sustains post-drop dust plumes and elevated key contrast across the 6 s fade window. |

### Scene Rows (`gravity_lattice`)

| Row | Wire | On-screen effect |
|---|---|---|
| `/vj/shear` | float 0..1 | Slides cantilevered floor bands outward into the chasm and spreads vertical shadow voids. |
| `/vj/collapse` | float 0..1 | Below yield threshold (`0.58`): poised mid-air suspension; above threshold: hysteretic 12-wave ballistic calving. |
| `/vj/datum` | float 0..1 | Sweeps the living cobalt datum sheet from `-22 m` to `+96 m` through a critically damped gantry spring. |
| `/vj/glow` | float 0..1 | Brightens the datum plane and every surface it lights, and thickens the strands. Leaves a faint seam at 0 and a blazing seam with strong cobalt wall bounce at 1. |
| `/vj/key` | float 0..1 | Swings the raking directional key light smoothly from grazing left (`-70 deg`) to grazing right (`+70 deg`). |
| `/vj/cam_speed` | float 0..1 | Controls integration speed of the incommensurate autonomous drift harmonics. |

## Camera Shots (`min(cam, 3)`)

- **Shot 0 (`cam = 0`)**: Worm's-eye view straight up the true-black chasm (`y = -58 m`, `z = +52 m`, FOV 52 deg).
- **Shot 1 (`cam = 1`)**: Sweeping low three-quarter diagonal along the right tower (`x = -14.8 m`, `y = -30 m`, `z = +34 m`, FOV 47 deg, roll +0.055 rad) with vast true-black negative space on the left.
- **Shot 2 (`cam = 2`)**: Medium-close architectural study tracking `datumY` (`y = datumY - 26 m`, `z = +49 m`, FOV 50 deg) focused on the living datum seam biting into stratified basalt and forged steel cliff edges.
- **Shot 3 (`cam = 3`)**: High oblique abyss overlook (`y = +228 m`, `z = +26 m`, FOV 50 deg, tracking `datumY`) looking steeply down into the chasm; stepped flanking tower cliffs grip the left and right edges and plunge 300+ m into true black around the feathered multi-strand cobalt datum seam and falling masses.

## Static GPU Budget

- `8` scene draw calls (`5` architectural pools, `1` shard pool, `1` dust pool, `1` datum sheet).
- `2,861` total fixed-capacity instances (`144` megaslabs, `364` steel spines, `84` cantilever decks, `84` rigid 5-slab clusters, `1,080` architectural scale mullions, `594` cleaved shards, `510` dust motes, `1` datum sheet).
- `4,963` unique vertices / `520,935` rendered vertices; `5,426` unique triangles / `177,756` rendered triangles.
- `2.67 MB` procedural PBR textures (`2 x 512x512` RGBA8 + mipmaps).

## Verification Flow

Run from repo root:

```bash
# 1. Pure CPU tests (control kinematics, geometry integrity/winding, 6-tier scale order, zero-teleport transforms, GPU budget)
node --test three/scenes/gravity_lattice/tests/*.test.mjs

# 2. Build production bundle into three/scenes/gravity_lattice/dist/
node three/kit/build.mjs three/scenes/gravity_lattice

# 3. Single-frame WebGPU smoke check under GPU lock
python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs --smoke

# 4. Full capture (20 beauty stills, 20 value stills, 12-frame 4 s drop strip, GPU pass timing) under GPU lock
python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs

# 5. Forensic quantitative gates and 480 px contact sheets (no GPU lock required)
python3 three/scenes/gravity_lattice/tools/check.py
```

Clean value-pass preview URL query: append `&value=1` to any `?replay=...&still=1&t=...` URL.
