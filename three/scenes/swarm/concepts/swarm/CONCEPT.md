# Concept: Swarm (Planet Slot, Round 2)

Orbital view of a backlit eclipse Planet surrounded by `131,072` WebGPU compute-simulated debris boulders, spiral ring streams, and tectonic crust fragments rendered in a single HDR pass compatible with `three/kit` v0.4.

## 1. Single-Pass Kit-Compatible Architecture

Round 2 removes the `0.55x` `swarmPass`, the duplicate depth occluder, and the 9-tap PSF blur. All geometry renders inside one `THREE.Scene` and one `THREE.PerspectiveCamera` at `internalScale = 0.875` (`1680x945` -> `1920x1080`), through thresholded bloom, `AgXToneMapping`, `SRGBColorSpace`, and black-floor-safe IGN dither (pure `0` stays exact `0`).

Porting directly into `three/kit` drops only the standalone `RenderPipeline` wrapper and returns `{ scene, camera }` while driving `ctx.post.bloom` from the same uniforms.

### Scene Draw Layers (`20` draw calls including bloom pyramid)

1. **`coreMesh` (`SphereGeometry(0.996)`, opaque, `depthWrite = true`)**: pitch-black obsidian Planet core with one concentrated backlit eclipse crescent along the upper-left limb (`9:30-11:00`).
2. **`atmMesh` (`SphereGeometry(1.095)`, `BackSide`, `AdditiveBlending`)**: grazing backlit atmospheric corona and concentrated diamond-ring eclipse flare anchored at the sun vector.
3. **`ringMesh` (`RingGeometry(1.30, 2.04)`, `NormalBlending`, `alpha <= 0.09`)**: strictly subordinate optical dust veil that fades to `<= 12%` in `build` and `drop` so compute particles carry ring identity.
4. **`debrisSprite` (`45,056` particles, `NormalBlending`, `depthTest = true`, `depthWrite = false`)**: discrete 3D-lit rocky ring boulders, clumped stream shards, and fractured crust chunks shaded with smooth organic contours and directional sun normals (`uSunDirView`).
5. **`dustSprite` (`81,920` particles, `AdditiveBlending`, `depthTest = true`, `depthWrite = false`)**: fine forward-scattering ring dust, curved limb streams, shock plumes, and subtle warm night-side coastal city constellations.
6. **`starSprite` (`4,096` particles, `AdditiveBlending`)**: cone-filtered warm-ivory deep-space stars (`minPx = 3.1`) excluded from the Planet-and-ring ROI.

## 2. Power-Law Particle Size and Luminance Tiers (`131,072` total)

`simulation.js` advances all `131,072` particles (`512` workgroups x `256` threads) in four `vec4<f32>` storage buffers (`posBuf`, `velBuf`, `homeBuf`, `metaBuf` = `8.0 MiB` total GPU storage):

| Tier | Index Range | Count | Blending | 1080p Size | `minPx` | Role across `calm` -> `build` -> `drop` -> `stress` |
|---|---|---:|---|---|---|---|
| 0 | `0..3,583` | `3,584` | Normal (3D-lit) | `3.8..9.6 px` | `3.4` | Hero ring boulders and shepherd chunks; orbit in Cassini lanes (`calm`), clump into spiral crests (`build`), blast into curved 3D arcs (`drop`/`stress`). |
| 1 | `3,584..28,671` | `25,088` | Normal (3D-lit) | `2.6..4.4 px` | `2.7` | Mid-size clumped ring streams; reorganize into twin logarithmic spiral arms (`build`) and sheared orbital fountains (`drop`/`stress`). |
| 2 | `28,672..45,055` | `16,384` | Normal (3D-lit) | `2.5..5.6 px` | `2.4..2.7` | Fractured Planet crust shards; dark and flush in `calm`, peeling off limb fault bands in `build`, launching along curved Coriolis trajectories in `drop`/`stress`. |
| 3 | `45,056..96,255` | `51,200` | Additive | `2.3..3.0 px` | `2.35` | Fine ring dust and spiral wakes carrying strong Henyey-Greenstein forward scattering near the eclipse arc. |
| 4 | `96,256..118,783` | `22,528` | Additive | `2.3..3.5 px` | `2.35` | Tectonic fissure embers and incandescent ballistic shock plumes; dark in `calm`, glowing off limbs in `build`/`drop`/`stress`. |
| 5 | `118,784..126,975` | `8,192` | Additive | `2.4..3.2 px` | `2.45` | Subtle warm sodium-gold coastal city constellations on the dark night hemisphere, placed away from the Planet face center. |
| 6 | `126,976..131,071` | `4,096` | Additive | `>= 3.1 px` | `3.1` | Quiet warm-ivory deep-space background stars. |

### Anti-Twinkle Energy Conservation

Every sprite computes `clampedSize = max(desiredSize, worldPerPx * minPx)` with `minPx >= 2.35`, scales radiance or alpha by `(desiredSize / clampedSize)^2 / sqrt(stretch)`, and shades with smooth radial rolloff kernels (`smoothstep(1.0, 0.14, rNorm2)` on lit boulders; Gaussian `exp(-2.9 * r2) * smoothstep(1.0, 0.18, r2)` on additive grains).

## 3. Back-Lit Eclipse Optics and Steady Compact Framing

- **Sun vector**: `uSunDir = normalize(-0.76, 0.28, -0.59)` sits behind the Planet's upper-left limb (`10:00-11:00`). The Planet's near face (`dot(N, uSunDir) < 0`) stays dark obsidian (`center luma <= 0.035`), while grazing Fresnel and view-aligned solar scattering create one concentrated focal peak (`p99.9 / max(p90, 0.05) = 4.36..16.46`).
- **Forward scattering**: ring boulders (`g = 0.46`) and fine ring dust (`g = 0.56`) apply normalized Henyey-Greenstein phase gain `(1 - g^2) / (1 + g^2 - 2g * dot(viewRay, uSunDir))^1.5`, lighting the backlit left-upper ring arc most strongly.
- **Planetary shadow umbra**: every ring particle evaluates cylindrical eclipse test `proj = dot(pos, uSunDir)`, `perp = length(pos - uSunDir * proj)`, `outOfShadow = max(smoothstep(-0.12, 0.18, proj), smoothstep(0.84, 1.16, perp))`, carving a deep shadow umbra across the right-hand ring arc.
- **Framing**: fixed `36 deg` lens at `dist = 5.00`, `elev = 0.30 rad`, `target = (0.04, -0.21, 0.0)` with zero `/vj/height` zoom. All four 5% frame borders stay `<= 0.0014` bright share and lower-half fill stays `<= 0.17` in `drop` and `stress`.

## 4. Warm OKLCH-Safe `/vj/hue` Mapping

`/vj/hue` in `[0, 1)` filters along the shortest arc on the 2D unit circle `(cos, sin)` (`tau = 220 ms`, zero wrap jump across `0.997 -> 0.000`). All four quadratic anchor palettes (`blendCircle4`) lie inside warm linear-RGB space:

- `hue ~ 0.64` (`calm`): burnished sodium gold and deep bronze (mean OKLCH `83.7 deg`).
- `hue ~ 0.89` (`build`, `drop`): sodium gold and molten amber-copper (mean OKLCH `74.3..75.0 deg`).
- `hue ~ 0.14`: deep furnace copper and warm ochre (mean OKLCH `58..69 deg`).
- `hue ~ 0.39` (`stress`, +180 deg turn): volcanic crimson-copper and molten gold (mean OKLCH `53.6 deg`).

Because the convex hull of all four warm anchors never approaches Gravity Lattice's cobalt band (`230..290 deg`, centered near `264 deg`), chromatic leakage into `230..290 deg` (and above `190 deg`) measures **`0.000000`** across `calm`, `build`, `drop`, `stress`, and all 8 steps `hue0..hue7`.

## 5. Core-Row Signal Bindings (Zero Legacy Rows)

`controls.js` drives all state transitions exclusively from `three/kit` core rows; legacy `/vj/height` and `/vj/fog` are ignored.

| Core Row | Visual and Physical Mechanism | Shaping / Clamps |
|---|---|---|
| `/vj/level` | Scales agitation, eclipse crescent boost, ring dust/boulder luminance, and bloom strength. | AR `45 ms / 280 ms`; soft shoulder `x / (1 + 0.60x)`. |
| `/vj/bass` | Drives `bassBreath` and `agitation` -> `buildFactor` (uncoils calm rings into twin logarithmic spiral arms, braided vertical weave, and ring precession; peels limb crust streams). | AR `35/90 ms` atk, `290/420 ms` rel. |
| `/vj/beat` | Spawns radial ring resonance wave (`beatWave`, `beatEnergy`) sweeping inner to outer rings. | Edge `>= 0.45`; decay `exp(-2.0 * age)`. |
| `/vj/intensity` | Scales turbulence, `rupture` floor, and highlight luminance across `show__drowning` band `0.38..0.565` plus manual headroom `0.565..1.0`. | AR `220 ms / 480 ms`; soft shoulder `x / (1 + 0.55x)`. |
| `/vj/shock` | 4-slot overlapping shock buffer; blasts both Planet crust shards (up to `r ~ 1.66`, no `1.028` clamp, no `limbGuard`) and ring boulders (no `0.006` clamp) along curved Coriolis/orbital arcs, then reforms via spring-damper gravity. | Edge `> 0.12`; `frontAngle = 0.05 + 1.55 * age^0.82`, `ringRadius = 1.06 + 1.58 * age`; soft per-particle feathered outer brake. |
| `/vj/strobe` | Brief accent on backlit eclipse crescent and corona without full-frame flash (`clip = 0.0`). | AR `14 ms / 85 ms`. |
| `/vj/energy` | Scales planetary spin and Keplerian orbital speed. | AR `280 ms / 480 ms`. |
| `/vj/hit` | Momentary crust and ring rupture accent (`+0.85`, capped `<= 1.0`). | Instant atk / `380 ms` decay. |
| `/vj/hue` | Continuous shortest-arc rotation across the 4-quadrant warm OKLCH palette. | Unit-circle filter `220 ms`. |
| `/vj/build`, `/vj/breakdown`, `/vj/drop`, `/vj/drop_env` | Supported kit v0.1 song rows feeding `agitation`, `rupture`, and shock spawning when sent by Magic. | Clamped `[0, 1]`. |

## 6. Measured GPU Budget and Acceptance Numbers

Measured on Apple Silicon via `capture.mjs` (`1920x1080` output, `internalScale = 0.875`, `131,072` particles, `20` draw calls, 120 warmed frames):

| State | `p50Ms` | `p95Ms` | `gpuRenderMs` | `gpuComputeMs` | Mean Luma | Black (`<0.02`) | Fill (`>0.05`) | Lower (`>0.05`) | Focal Ratio | Resolved Particles | OKLCH `230..290` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `calm` | `2.3 ms` | `3.4 ms` | `8.71 ms` | `0.099 ms` | `0.0235` | `0.877` | `0.098` | `0.059` | `16.46` | `1,653` | `0.000` |
| `build` | `2.3 ms` | `3.7 ms` | `8.18 ms` | `0.098 ms` | `0.0296` | `0.852` | `0.116` | `0.105` | `10.82` | `3,369` | `0.000` |
| `drop` | `2.3 ms` | `3.6 ms` | `7.37 ms` | `0.121 ms` | `0.0508` | `0.744` | `0.202` | `0.170` | `4.36` | `6,717` | `0.000` |
| `stress` | `2.3 ms` | `3.6 ms` | `7.69 ms` | `0.122 ms` | `0.0497` | `0.737` | `0.201` | `0.151` | `4.51` | `5,556` | `0.000` |

- **Determinism & runtime**: 25/25 states (`calm`, `build`, `drop`, `stress`, `calm_lock`, `build_lock`, `drop_lock`, `idle`, `motion0..5`, `shock0..2`, `hue0..7`) pass with `0` console errors/warnings, `backend: "webgpu"`, bit-exact `drop.png` recapture (`sha256` prefix `2b3288610b049498`), `clip = 0.0`, and `max switchCompileMs = 4.6 ms`.
- **Camera-locked structural change**: mean-luma-matched `1 - SSIM` = `0.3011` (`calm_lock` vs `build_lock`) and `0.4524` (`calm_lock` vs `drop_lock`); normal `0.3236` and `0.4526`. 3D dispersion rises `calm < build < drop`: `ringVerticalP95` `0.023 -> 0.610 -> 0.843`, `ringRadialP95` `2.014 -> 2.245 -> 2.299`, `crustP95Alt` `0.006 -> 0.239 -> 0.342`.
- **Temporal & shock stability**: `motion0..5` `lap_ratio = 1.029`, `lap_mean = 0.0069`, `max_isolated_shimmer = 0.000849 (< 0.001)`; `shock0..2` deltas `0.0322 / 0.0422 / 0.0427`, `clip = 0.0`.
- **Two-slot mix (`mix.py` against Gravity Lattice concept & production `cam1`)**: `hue_overlap = 0.0`, `fade_clip = 0.0`, `add_clip = 0.0015..0.0086`, and `240x135` crossfade contrast `0.2345..0.3397`.

