# Horizon — Planet Slot Concept Slice

Close-orbit Schwarzschild black hole and relativistic accretion disk rendered in a fullscreen WebGPU/TSL pass (`three@0.187.0`, AgX tone mapping, linear HDR, high-threshold bloom, Bayer dithering).

## 1. Visual References and Borrowed Mechanics

- ***Interstellar* (Double Negative DNGR / James et al. 2015, Gargantua)**
  - **Value ratio:** 65 to 84% true-black negative space (`luma < 0.02`) framing an unbroken pitch-black event horizon shadow (`b_c = 3*sqrt(3)/2 * r_s = 2.598 r_s`), sculpted mid-value turbulent plasma with dark silhouetted foreground dust lanes, and one concentrated approaching Doppler focal peak.
  - **Relativistic optics:** Exact Schwarzschild null geodesic light bending (`u'' = 1.5 u^2 - u` in the ray's 2D orbital plane) lifts the far side of the accretion disk cleanly over and under the shadow, pairs a sharp asymmetric Doppler-weighted primary photon ring (`n=1`) with a faint demagnified secondary sub-ring (`n=2`), and shifts the approaching left limb brighter and hotter (blue-white) while reddening and dimming the receding right limb (deep copper-crimson ember).
  - **Framing & lens grammar:** Fixed 43° vertical FOV (`tan(21.5°)` — zero lens beat pumping), lower-third equatorial foreground sweep (`13°` to `26°` inclination) preserving an unbroken shadow void, and high-threshold tight optical glare (`threshold = 1.78`, `radius = 0.22`) so the shadow cavity stays obsidian black.
- ***2001: A Space Odyssey* (Douglas Trumbull, Star Gate)**
  - **Color temperature & spectral sweep:** Curated 4-anchor unit-circle astrophysical spectrum (`Solar Gold` -> `Burnished Copper` -> `Star Gate Cyan / Cold Pulsar` -> `Nocturnal Indigo-Bronze`) rotated smoothly by `/vj/hue` on `S^1` while preserving exact Rec. 709 blackbody luminance and keeping the hottest approaching core incandescent white/blue-white.
  - **Monumental symmetry with directional flow:** Iconic eye-and-arch silhouette anchored near center-left, with radial relativistic Mach shockwave arcs and dark trailing rarefaction wakes sweeping outward through sheared plasma during drops.
- ***Gravity* (Emmanuel Lubezki / Framestore, orbital exteriors)**
  - **Deep-space starfield discipline:** Sparse, non-uniform power-law stellar magnitudes (1.5–2.2 px photographic pinpoints with realistic O/B/A/F/G/K spectral tints) over pure black void rather than noisy milky nebulae or oversized glow dots.

## 2. Temporal Grammar Across Three Timescales

| Timescale | Calm (`157.5..166.5 s`) | Build (`210.0..219.2 s`) | Drop (`213.0..222.2 s`) | 30 s OSC Silence (`idle`) |
|---|---|---|---|---|
| **Sub-second hits** (`10–250 ms`) | Quiet; faint inner rim shimmer only | Tightening beat-synced photon-ring pulse; bass thickens dust/plasma contrast | Crisp photon-ring beat flares (`12/145 ms`), bass turbulence surge (`28/240 ms`), overlapping radial Mach shockwaves (`shock0..shock2` at `0.02/0.15/0.60 s`) launching from ISCO (`3.15 r_s`) to outer disk (`9.6 r_s`) | None; zero stray pulses |
| **Multi-bar phrases** (`1–8 s`) | High oblique (`26.0°`), wide orbital stand-off (`19.7 r_s`), slight counter-bank (`-4°`), sparse laminar indigo-bronze swirls | Pitching down (`19.1°`), tighter orbit (`18.8 r_s`), banking `+4.5°`, thicker braided copper filaments and emerging dark equatorial dust belt | Monumental close orbit (`16.4°`, `17.0 r_s`, `+11.5°` roll), wide flared crown (`r_out = 10.1 r_s`), tight ISCO (`3.24 r_s`), bold Mach compression arcs + rarefaction wakes | Gentle autonomous inclination breathing (`±4.2°` over ~45 s period) |
| **Slow drift** (`10–60+ s`) | Continuous slow orbital precession (`0.028 rad/s`) + dual-phase Keplerian shear (`omega ~ r^-1.32`) that never over-winds | Steady orbital sweep + accelerating Keplerian plasma shear + unit-circle palette walk | Peak orbital drift + rapid sheared plasma turnover + smooth hue continuity across `0.99 -> 0.01` seam | Deliberate continuous orbital drift (`0.036 rad/s`) and eternal dual-phase Keplerian plasma shear; zero stasis, zero NaN drift |

## 3. Signal Table (Live Wire Behavior & Shaping)

Observed wire bands come from `docs/port/osc/show__drowning.jsonl.gz` (287.4 s, 261,523 packets). Every continuous wire input is sanitized (non-finite dropped, clamped to contract range) before shaping.

| Contract Row | Kit Scope (`three/kit/API.md`) | Observed Live Wire Band | Physical Visual Mechanism | Transfer Curve | Attack / Release | Worst-Case Clamp (`stress`) |
|---|---|---|---|---|---|---|
| `/vj/level` | Shared core v0 | `0.061..1.000` (~101 Hz, max step `0.341`) | Radiative plasma temperature, inner ISCO emissivity, slow macro disk flare | Linear + slow phrase envelope `0.46 + 0.48 * env` | `35 ms / 260 ms` (slow `320 / 750 ms`) | `radiativeTemp <= 1.06`, HDR soft-knee at `1.62` |
| `/vj/bass` | Shared core v0 | `0.000..1.000` (~101 Hz, max step `0.627`) | Vertical disk scale height `H(r)`, Keplerian spiral shear twist, braided filament & dust contrast | `0.08 + 0.84 * env + 0.22 * slow` | `28 ms / 240 ms` (slow `300 / 700 ms`) | `diskThickness <= 0.25 r_s`, `turbulence <= 1.05` (no shadow pinhole) |
| `/vj/beat` | Shared core v0 | `0.000..1.000` (~101 Hz, 241 edges) | Asymmetric relativistic photon-ring (`n=1/n=2`) brightness & subtle bloom trigger (zero camera FOV pump) | `0.90 * env` additive ring boost | `12 ms / 145 ms` | `photonPulse <= 1.05` |
| `/vj/hue` | Shared core v0 | `0.000..0.997` (1.5 Hz, wraps `0.997 -> 0.000`) | Smoothly rotates 4-anchor astrophysical blackbody palette while preserving exact Rec. 709 luminance & hot-core white | Shortest-arc `S^1` unit-circle vector `(cos 2pi h, sin 2pi h)` with `+0.1438` artistic phase alignment | `320 ms` symmetric on `S^1` | Unit-length renormalized; antipodal break deterministic |
| `/vj/intensity` | Shared core v0 | `0.320..0.582` (~101 Hz, narrow auto band) | Master plasma source-function gain & close-orbit drop pull | Piecewise expansion across `0.32..0.58` (`0.82 -> 1.18`), exponential soft ceiling above `0.58` | `100 ms / 400 ms` | Hard asymptotic cap `<= 1.26`; `exposure <= 1.08` |
| `/vj/strobe` | Shared core v0 | `0.000..0.510` (near-zero except drop flashes) | Localized electric sheen on photon ring only (never full-screen whiteout) | `0.22 * env` capped boost | `10 ms / 85 ms` | `strobeHighlight <= 0.22`; `clip = 0.0` at `strobe = 1.0` |
| `/vj/energy` | Shared core v0 | Default `0.30` (manual fader `0..1`) | Orbital camera drift velocity and Keplerian advection rate | Linear scaling of angular speed `0.028..0.054 rad/s` | `250 ms / 650 ms` | Clamped `[0, 1]`; `camRadius >= 16.0 r_s` |
| `/vj/shock` | Shared core v0 | `0.000..1.500` (50 ms pulses, min gap `0.35 s`) | Launches overlapping radial Mach shockwave compression crests + dark trailing rarefaction wakes + subtle geodesic lensing ripple | 4-slot pre-allocated ring buffer (rising edge >0.05; boosts peak within 65 ms without resetting age); `r(t) = 3.15 + 6.4(1 - e^-4.2t) + 1.1t` | `25 ms` rise / `e^-1.8t` decay (`1.55 s` life) | Max 4 slots; `shockCrest <= 1.65`, `lensRip * 0.045` |
| `/vj/hit` | Shared core v0 | Trigger `0..1` (manual pad) | Brief orbital drift surge & faint photon-ring shimmer (no FOV jump) | Rising-edge impulse added to bounded accumulator | `20 ms / 420 ms` | Capped `<= 1.0` |
| `/vj/cam` | Shared core v0 | `0..11` int | Reserved for kit camera preset switching (not required in single continuous close-orbit slice) | Integer round | Instant | Clamped `[0, 11]` |
| `/vj/height` | Proposed scene row (`three: planet`) | `0.237..0.336` (~106 Hz, narrow auto band) | Camera inclination angle (`13°..26°` across auto band; `11.8°..42°` on full manual `0..1` sweep) & orbital stand-off | Piecewise S-curve centered on `0.237..0.336` | `300 ms / 380 ms` + `180/220 ms` rig ease | Clamped `11.8°..42°` (never bisects shadow or flattens to pancake) |
| `/vj/fog` | Proposed scene row (`three: planet`) | `0.293..0.458` (~107 Hz, narrow auto band) | Localized outer-disk dusty sheen only (zero sky/black-floor lift) | Expanded across `0.29..0.46` (`0.22 -> 0.75`) | `450 ms / 600 ms` | `coronaGlow <= 0.60`, strictly gated inside disk `rho <= r_out` |

## 4. Pass-by-Pass GPU Budget & Measured Timing

### Pass Architecture (14 draw calls total, zero compute passes, zero per-frame JS allocations)

1. **`scenePass` (`HalfFloatType` RGBA16F, `internalScale = 0.75` -> `1440x810`):** 1 fullscreen quad running 88-step constant-step incremental-trig Velocity-Verlet Schwarzschild Binet integration (`u'' = 1.5 u^2 - u`). Disk shading runs **only** at exact `y = 0` plane crossings (`phiCross <= 3.76`, typically 1–2 crossings/pixel x 3 front-to-back slab layers x 2 mipmapped taps), followed by cone-filtered analytic `n=1/n=2` photon rings and 1 hardware-mipmapped 6x-tiled octahedral starfield tap.
2. **`BloomNode` (`HalfFloatType`, `0.5` resolution scale -> `960x540` down to `60x33`):** 12 fullscreen passes (1 luminosity high-pass at threshold `1.78`, 5 horizontal + 5 vertical separable Gaussian mips, 1 mip composite).
3. **`RenderPipeline` Final Output (`1920x1080` sRGB):** 1 fullscreen quad compositing linear HDR + bloom, applying `THREE.AgXToneMapping` + `THREE.SRGBColorSpace` via `renderOutput`, and applying black-gated 1-LSB `bayerDither` to eliminate 8-bit dark banding.

### Texture & Buffer Footprint

- Procedural seamless isotropic plasma `DataTexture`: `512 x 512 x RGBA8` + mipmaps (~1.33 MB VRAM).
- Procedural seamless tileable starfield `DataTexture`: `1024 x 1024 x RGBA8` + mipmaps (~5.33 MB VRAM).
- Offscreen `HalfFloatType` render targets (`1440x810` scenePass + `960x540` bloom pyramid): ~21 MB VRAM.
- **Total GPU memory footprint:** ~28 MB (zero external assets, zero runtime buffer allocations).

### Measured Warmed Timings (Apple Silicon, Headless Chrome WebGPU, 1920x1080 output, 120 frozen frames/state)

| State | `internalScale` | Wall `p50Ms` (`onSubmittedWorkDone`) | Wall `p95Ms` | `gpuRenderMs` (`resolveTimestampsAsync`) | `switchCompileMs` | `drawCalls` |
|---|---|---|---|---|---|---|
| `calm` | `0.75` (`1440x810`) | **4.7 ms** | 8.3 ms | 39.89 ms* | 8.6 ms | 14 |
| `build` | `0.75` (`1440x810`) | **3.0 ms** | 3.9 ms | 23.36 ms* | 11.1 ms | 14 |
| `drop` | `0.75` (`1440x810`) | **3.5 ms** | 5.3 ms | 29.01 ms* | 8.4 ms | 14 |
| `stress` | `0.75` (`1440x810`) | **4.5 ms** | 6.2 ms | 39.58 ms* | 8.7 ms | 14 |

*\*Note on `resolveTimestampsAsync("render")` on Apple Silicon Metal TBDR:* Three.js r187 sums `endTime - startTime` across all 14 render passes per frame; Metal executes pipelined TBDR passes concurrently, so summed per-pass spans exceed wall-clock completion (`onSubmittedWorkDone`) by ~7–9x. True end-to-end GPU frame completion (`p50Ms` = **3.0–4.7 ms**) already meets the **<= 5 ms** budget at `0.75` scale.

### Path to Guaranteed <= 5 ms `p95` Headroom in Live `three-host`

1. Drop `BloomNode` from 5 mips (12 passes) to a 3-mip Kawase/dual-filter bloom inside `three/kit` (saves 6 passes / ~1.0 ms).
2. Add optional `internalScale = 0.67` (`1286x724`) + single-pass RCAS sharpen (`FSR1Node.js`) if running alongside heavy `ipc` `readPixels` (~11 ms) on a base M1 GPU.
3. Under `--capture-mode sck` or async readback in `three/kit`, full `0.75`–`1.0` scale runs comfortably at 60 fps with >10 ms headroom.

## 5. Contrast with the Colossus Slot & Two-Slot Composite Behavior

| Dimension | Colossus Slot (`godot/colossus` / future three.js) | Horizon (Planet Slot) | Live Mix Synergy |
|---|---|---|---|
| **Scale & Archetype** | Monumental vertical grounded figure & temple ruins, tens of meters tall | Astronomical orbital singularity, light-minute scale | Grounded earthy vertical mass vs weightless cosmic radial void — zero silhouette competition |
| **Spatial Frequency** | Large low-frequency architectural/rock silhouettes | Crisp focal ring & medium-to-fine sheared swirling plasma threads surrounded by 65–84% empty void | High-contrast focal ring punches cleanly through mid-key terrain without busy clutter |
| **Palette Temperature** | Muted warm-stone / misty atmospheric mid-key (`mean ~ 0.378`, `black ~ 0.009`) | Obsidian black floor + warm molten amber-gold / nocturnal indigo-bronze / cold pulsar cyan | Complementary dark key lets Horizon layer over Colossus via both crossfade and additive blend |
| **Focal Placement** | Monumental vertical center/lower mass | Off-center left-weighted relativistic Doppler crescent + circular void eye | Eye reads both layers simultaneously without colliding focal blobs |
| **Composite Metrics (`check.py` vs `colossus-baseline.jpg`)** | Stand-in mid-key `mean = 0.378`, `p95 = 0.692` | Crossfade clip: **`0.000`** (`calm/build/drop`, limit `< 0.05`); Additive clip: **`0.010`** (`calm`), **`0.018`** (`build`), **`0.037`** (`drop`, limit `< 0.25`); `240x135` grayscale contrast `p95-p10`: `0.294 / 0.337 / 0.533` solo, `0.278 / 0.282 / 0.365` crossfaded | Zero highlight blowout in crossfade or additive mix; unmistakable black-hole silhouette reads down to 240 px luma |
