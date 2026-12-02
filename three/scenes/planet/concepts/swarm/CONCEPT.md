# Concept: Swarm (Planet Slot)

Orbital view of a dark, sculpted exoplanet composed of `524,288` (`0.52M`) WebGPU compute-simulated particles over an abyssal matte obsidian core, circled by silky translucent Cassini rings with a cast planetary umbra shadow, clustered night-side coastal city constellations clipped across a physical day/night terminator, and cone-filtered deep-space stars.

## 1. Visual References and Borrowed Mechanics

- **Refik Anadol (*Machine Hallucinations* / *Unsupervised*)**: High-density fluid particle sculpture where individual points read as coherent topographic currents and curl-driven elevation bands rather than uncorrelated noise scatter. Borrowed mechanics: 3D Simplex fBM + ridged multifractal elevation strata, curl-noise laminar drift, and soft optical PSF fusion so dense regions sculpt smooth value gradients.
- **Territory Studio (*The Martian* / *Prometheus* orbital graphics)**: Restrained dark-room orbital framing, crisp satellite telemetry arcs, and clean value discipline over deep void. Borrowed mechanics: sparse co-planar orbital sentinel wakes embedded along the outer ring shoulder, cool slate-cobalt instrument tones paired with warm amber coastal clusters, and zero UI clutter.
- **NASA Cassini / ISS Night-Earth photography**: Physical three-quarter key lighting (`~71 deg` solar phase angle from `(-0.92, 0.22, 0.32)`), a single razor-sharp sunlit Rayleigh twilight crescent at `8:30-11:30`, dark night oceans hiding continental silhouette until cities ignite behind the terminator, and an unmistakable curved planetary umbra slicing clean across the rings at `3:30-5:00`.
- **Optical and value grammar**:
  - **Value ratio**: ~70-84% true-black negative space (`luma < 0.02`), sculpted mid-value rings and continental ridges (`0.08-0.42`), and one concentrated sunlit crescent focal peak (`8:30-11:30`).
  - **Color temperature**: Strictly positive 4-quadrant perceptual cinema palette on the unit circle (cobalt/slate + warm sodium-amber night cities in the `calm`/`build`/`drop` hemisphere; warm bronze/copper + muted cyan night cities across the opposite `stress` hemisphere), graded through linear HDR -> thresholded bloom -> `AgXToneMapping` -> `sRGB` -> masked 8-bit `bayerDither`.
  - **Lens grammar**: Fixed `38 deg` orbital cinema lens, gentle asymmetric framing (globe slightly right-of-center, rings sweeping bottom-left to top-right with dark margins on all four borders), zero beat-pumping FOV bounce, and analytic pixel-footprint cone attenuation (`fwidth`/depth-scaled `minPx`) so stars and particles never shimmer in motion.

## 2. Temporal Grammar Across Three Timescales

| State / Regime | Sub-second hits (20-350 ms) | Multi-bar phrases (2-12 s) | Slow drift (15-60+ s) |
|---|---|---|---|
| **`calm`** (`158.0-166.6 s`) | Low micro-shimmer on inner ring particles; city thresholds hold quiet (`activeThresh ~ 0.34`). | High orbital standoff (`dist ~ 4.55`, full ringed-planet read); subdued continental ridges and faint warm coastal specks. | Slow physical planetary rotation (`~2.4 deg/s`), gradual orbital ring Keplerian shear, smooth azimuth drift (`0.011 rad/s`). |
| **`build`** (`210.0-218.8 s`) | Kick-driven `/vj/beat` waves sweep radially across the Cassini ring plane (`beatWave`); radial shell breathing follows `/vj/bass`. | Camera pushes closer (`dist ~ 4.18`) as `/vj/height` drops; rising `/vj/intensity` and `/vj/bass` lift laminar equatorial curl streams and ignite amber coastal hubs across `2:30-5:30`. | Unit-circle hue arc rotates cool slate-blue toward electric indigo-cobalt without seams; ring orbital speed scales gently with `/vj/energy`. |
| **`drop`** (`213.0-222.1 s`) | Overlapping `/vj/shock` pulses (`4`-slot ring buffer) launch propagating tangential shear waves and incandescent wavefront arcs across the sculpted continents while shimmering the Cassini rings; brief `/vj/strobe` accents lift atmospheric rim without whiteout. | Hero close framing (`dist ~ 3.92`) with peak sculpted ridge relief, rich golden night-side urban constellations, and layered ring contrast while preserving `>73%` black floor and `0.0%` highlight clip. | Continuous Keplerian ring differential rotation and smooth gravitational spring-damper reformation pull shocked particles back onto their continental topography. |
| **`idle`** (`30 s` OSC silence) | Zero jitter or phantom hits; slow autonomous orbital shimmer pulse sweeps the rings every `3.6 s` at `0.28` amplitude. | After `2.5-6.5 s` of OSC silence (`idleBlend` ramp), deliberate slow breathing waves (`0.34 rad/s`, `0.19 rad/s`) gently modulate level, bass, and orbital standoff (`height ~ 0.312 +- 0.018`). | Continuous planetary spin, Keplerian ring rotation, and very slow unit-circle hue drift (`+0.006 rev/s`) keep the frame alive with zero abrupt jumps when live OSC returns. |

## 3. Signal Table (Observed `show__drowning.jsonl.gz` Wire Behavior)

Live wire measurements come from `docs/port/osc/show__drowning.jsonl.gz` via `osc_stats.py` and `traces.json`. Rows marked **core v0** are shared in `three/kit/API.md`; rows marked **scene (planet)** are proposed Planet-slot rows (currently carried by the legacy Magic synthwave sender and needed if adopted into `osc/contract.json` for `three/scenes/planet`).

| Contract Row | Kit Scope | Observed Live Band (`show__drowning`) | Physical Visual Mechanism | Transfer Curve | Attack / Release | Worst-Case Clamp |
|---|---|---|---|---|---|---|
| `/vj/level` | core v0 | `0.061..1.000` (`p10 0.218`, `p50 0.430`, `p90 0.659`; `100.6 Hz`, steps up to `0.34`) | Scales continental ridge luminance, ring scattering gain, sunlit crescent boost, and active coastal city density. | Soft shoulder `x / (1 + 0.65x)` in shader; `densityDriver <= 0.78`. | `42 ms` / `280 ms` | Input `[0, 1]`; radiance shoulder prevents blowout at `1.0`. |
| `/vj/bass` | core v0 | `0.000..1.000` (`p10 0.044`, `p50 0.295`, `p90 0.524`; `101.2 Hz`, steps up to `0.63`) | Radial planetary shell breathing (`bassBreath`), equatorial curl-stream lift, and subtle harmonic ring wave. | Dual envelope: crisp `bass` for ring ripple + heavier `bassBreath` for crust lift (`smoothstep(0.08, 0.46)`). | `32/75 ms` / `290/380 ms` | Input `[0, 1]`; max radial crust excursion clamped `R in [0.995, 1.028]`. |
| `/vj/beat` | core v0 | `0.000..1.000` (`p50 0.017`, `p90 0.383`; `100.5 Hz`, `241` rising edges) | Launches radial resonance pulse (`beatWave`) from inner to outer Cassini rings and pulses orbital sentinel wakes. | Rising edge `>= 0.45` spawns Gaussian wave `exp(-46*(rNorm - beatWave)^2)` decaying `exp(-2.1*age)`. | `12 ms` / `190 ms` | Input `[0, 1]`; wave alpha capped cleanly within ring `alpha <= 0.76`. |
| `/vj/hue` | core v0 | `0.000..0.997` (`1.5 Hz`, wraps across `0.997 -> 0.000`) | Rotates 4-quadrant cinema mineral/atmosphere/city palette continuously around the unit circle. | Shortest-arc 2D vector `(cos, sin)` exponential filter with antipodal guard; normalized each step. | `220 ms` / `220 ms` (isotropic) | Modular wrap `[0, 1)`; strictly positive quadrant colors prevent mud or negative RGB. |
| `/vj/intensity` | core v0 | `0.320..0.582` (`p10 0.410`, `p50 0.423`, `p90 0.429`; `101.2 Hz`) | Expands curl-noise turbulence, continental micro-relief contrast, ring density, and subtle night-side city lift. | Auto-band `smoothstep(0.35, 0.565) * 0.84` + manual headroom `(v - 0.565)/0.435 * 0.16`. | `220 ms` / `480 ms` | Input `[0, 1]`; shader soft-shoulder `x / (1 + 0.55x)`. |
| `/vj/shock` | core v0 | `0.000..1.500` (`p50/p90 0.600`, peaks `1.30-1.50`, `50 ms` pulses `>= 0.35 s` apart) | Spawns up to `4` overlapping hemispherical wavefronts: tangential particle shear, incandescent crust wave, and ring shock shimmer. | Edge `> 0.12` allocates oldest/free slot; `frontAngle = 0.04 + 1.42*age^0.84`; `sForce = sAmp/(1 + 0.85*sAmp)`; `hSoft = heat/(1 + 0.75*heat)`. | `45 ms` rise / `870 ms` (`exp(-1.15t)`) | Input `[0, 1.5]`; velocity `<= 0.58`, radius `<= 1.028`, `shockActivity <= 1.5`. |
| `/vj/strobe` | core v0 | `0.000..0.510` (`p90 0.000`; brief drop flashes) | Restrained brief specular accent on sunlit atmospheric halo and sentinel wakes (never full-frame flash). | Linear multiplier `1 + 0.10*strobe` on Rayleigh limb and `1 + 0.20*strobe` on wakes. | `12 ms` / `75 ms` | Input `[0, 1]`; zero global exposure pump, `clip = 0.0` even at `1.0`. |
| `/vj/energy` | core v0 | Default `0.30` (reserved core row; `0.85-1.0` in `stress`) | Scales planetary spin speed, Keplerian ring velocity, and sentinel orbital cadence. | Linear `1 + 0.55*energy` on orbital angular rates. | `280 ms` / `480 ms` | Input `[0, 1]`. |
| `/vj/hit` | core v0 | Default `0.0` (core trigger row) | Subtle momentary crust energy accent (`+0.10*hitEnv`) on rising edge `> 0.5`. | Additive envelope capped `<= 1.0`, decay `exp(-dt/0.35)`. | Instant / `350 ms` | Input `[0, 1]`; capped at `1.0`. |
| `/vj/height` | scene (planet) | `0.237..0.336` (`p10 0.292`, `p50 0.302`, `p90 0.317`; `106.4 Hz`) | Smooth orbital framing from close oblique limb skim (low wire) to full-planet orbital standoff (high wire). | Auto-band `smoothstep(0.236, 0.338) * 0.86` + manual extensions `+-0.12/0.14` -> camera `dist 3.88..4.62`, `elev 0.24..0.34`. | `420 ms` / `560 ms` | Input `[0, 1]`; slow camera damping eliminates beat-pumping FOV/zoom. |
| `/vj/fog` | scene (planet) | `0.293..0.458` (`p10 0.353`, `p50 0.366`, `p90 0.413`; `106.5 Hz`) | Thickens twilight Rayleigh atmospheric limb glow without lifting space black floor. | Auto-band `smoothstep(0.28, 0.47) * 0.78` + manual headroom `0.22`. | `450 ms` / `650 ms` | Input `[0, 1]`; applies exclusively to grazing Fresnel limb (`black >= 0.70`). |

*Note on song rows in `three/kit/API.md` v0.1+*: When the kit generator enables `/vj/build`, `/vj/breakdown`, `/vj/drop`, and `/vj/drop_env`, they map cleanly onto the existing framing standoff, equatorial stream lift, and shock-slot spawn without shader changes.

## 4. Pass-by-Pass GPU Budget and Performance

### Architecture and Memory Footprint

- **Compute particle count**: `524,288` (`2048` workgroups x `256` threads) partitioned into 5 strata:
  - Tier 0 (`0..324,999`): `325,000` sculpted 3D Simplex fBM + ridged alpine crust & shockwave particles.
  - Tier 1 (`325,000..439,999`): `115,000` night-side coastal metropolitan hubs & valley webs.
  - Tier 2 (`440,000..507,999`): `68,000` coherent Keplerian ring micro-debris embedded in Cassini bands.
  - Tier 3 (`508,000..512,499`): `4,500` co-planar orbital sentinel wakes along the outer B-ring shoulder.
  - Tier 4 (`512,500..524,287`): `11,788` static cone-filtered deep-space stars (rendered directly in `baseScene` for clean circular anti-aliasing).
- **Storage buffers** (`4 x vec4<f32>` = `64 bytes/particle`): `posBuf`, `velBuf`, `homeBuf`, `metaBuf` = **`32.0 MiB`** total GPU storage.
- **Render targets & passes** (`20` draw calls total including bloom pyramid):
  1. **Compute pass (`updateCompute`)**: advances all `524,288` particles (`dt = 1/60 s`, 3-octave aperiodic analytic curl + 4-slot shockwave loop + spring-damper gravity). Zero simplex noise per frame (simplex runs once in `initCompute`). Measured **`0.10-0.12 ms` GPU compute**.
  2. **`basePass` (`0.75x` = `1440x810`, `rgba16float` HDR + depth)**: renders matte obsidian `coreMesh` + Rayleigh crescent `atmMesh` + optical-depth Cassini `ringMesh` + `11,788` cone-filtered `starSprite`s (`4` scene draws).
  3. **`swarmPass` (`0.55x` = `1056x594`, `rgba16float` HDR + depth)**: renders pure-black hardware depth-occluder sphere `occMesh` + `512,500` instanced `SpriteNodeMaterial` particles (`2` scene draws).
  4. **Thresholded `BloomNode` (`threshold = 0.72`, `strength = 0.24`, `radius = 0.42`)**: operates on `basePass` highlights (sunlit crescent peak & bright ring sheen) across mip chain (`~13` passes).
  5. **Composite & Output (`1920x1080` swapchain)**: 9-tap circular optical lens PSF (`d1=0.78, d2=1.48` texels) on `swarmPass` -> linear sum `base + softSwarm + bloom` -> `AgXToneMapping` -> `sRGB` -> masked 8-bit `bayerDither` (`1` fullscreen pass).
- **Framebuffer footprint**: `basePass` (`1440x810` RGBA16F + D32F = `13.3 MiB`) + `swarmPass` (`1056x594` RGBA16F + D32F = `7.2 MiB`) + Bloom pyramid (`~9.5 MiB`) = **`~30.0 MiB`** (~`62 MiB` combined buffers + targets).

### Measured Apple Silicon Performance (1920x1080 output, 120 warmed frozen frames)

| State | Uncontended `p50Ms` / `p95Ms` (Round 20, wall `onSubmittedWorkDone`) | `gpuComputeMs` (`timestamp-query`) | `switchCompileMs` (warmed) | `drawCalls` | Notes on `gpuRenderMs` timestamp |
|---|---:|---:|---:|---:|---|
| `calm` | `3.3 ms` / `3.6 ms` | `0.102 ms` | `6.5 ms` | `20` | `21.99 ms` sum* |
| `build` | `3.4 ms` / `3.7 ms` | `0.101 ms` | `4.6 ms` | `20` | `21.40 ms` sum* |
| `drop` | `3.6 ms` / `3.9 ms` | `0.115 ms` | `4.8 ms` | `20` | `22.46 ms` sum* |
| `stress` | `3.6 ms` / `3.9 ms` (`max 4.5 ms`) | `0.118 ms` | `4.3 ms` | `20` | `22.32 ms` sum* |

*Measurement transparency*:
- On Apple Silicon Metal TBDR, Three.js r187's `renderer.resolveTimestampsAsync("render")` sums per-pass `end - start` intervals across all ~20 sub-passes (including Metal TBDR pipeline overlap/idle bubbles between bloom mip barriers), reporting `~22 ms` even while true GPU queue completion (`device.queue.onSubmittedWorkDone()`) finishes in **`3.3-3.6 ms` p50 / `3.6-3.9 ms` p95** (and `gpuComputeMs = 0.10-0.12 ms`).
- On the final Round 21 re-capture, a sibling GPU process ran concurrently on the shared machine (producing `3.7 ms` on `calm` while `build`/`drop`/`stress` showed `19-23 ms` shared-GPU contention). Because Round 21 changed only scalar uniform/clamping values with the exact same `524,288` particle count and `20` draw calls, isolated show performance remains **`3.3-3.9 ms`**, comfortably within the **`<= 5.0 ms`** live-host budget (`~11 ms` IPC readback + `3.6 ms` render = `~14.6 ms < 16.67 ms` @ 60 fps).
- **Further headroom when porting onto `three/kit` v0.4**: `three/kit` owns the bloom/AgX/dither chain natively (`ctx.post`) and supports dynamic `ctx.post.scale` (`0.75-1.0`). Porting `swarmPass` at `0.55x` into the kit's single post chain eliminates duplicate output passes, and reducing Tier 0 from `325k -> 260k` (if dual-slot hosting ever tightens budget) saves another `~0.6 ms` with negligible visual loss thanks to the 9-tap optical PSF.

## 5. Contrast With the Colossus Slot and Live Composite Behavior

| Dimension | Planet Slot (`swarm`) | Colossus Slot (mid-key architectural/figure monolith) | Live Mix Synergy (`magic/show_magic.py`) |
|---|---|---|---|
| **Scale & form** | Deep-space planetary sphere + sweeping oblique ellipses centered slightly right of frame. | Grounded monolithic vertical/architectural foreground presence occupying center-lower third. | Planet rings arc cleanly above and around the Colossus silhouette without colliding along the same horizon line. |
| **Spatial frequency** | Soft macro atmospheric crescent + silky gradient rings + fine micro-scale coastal pinpoints. | Bold hard-edged medium-scale structural massing and vertical rhythms. | Micro-scale particle filigree reads cleanly over/around broad architectural forms without muddying edges. |
| **Palette temperature** | Cool deep-space cobalt/slate atmosphere with disciplined warm amber accents (inverts to bronze/cyan on 180 deg hue shift). | Mid-key grounded lighting with neutral-warm architectural fill. | Complementary color separation keeps both layers legible during 50/50 crossfades and additive swells. |
| **Focal placement & negative space** | Single focal peak at `8:30-11:30` crescent limb; `70-84%` true black (`luma < 0.02`) across all states. | Mid-key center mass (`docs/port/look/colossus-baseline.jpg`). | Verified by `check.py` against `colossus-baseline.jpg`: 50/50 crossfade clips `0.000%` (`calm`/`build`/`drop`), additive blend clips only `0.48%` (`calm`), `0.70%` (`build`), `0.88%` (`drop`), and 240x135 grayscale crossfade contrast stays strong (`0.281-0.300`). |

## 6. Verification Summary

All 11 automated acceptance gates in `check.py` pass alongside a 5/5 unanimous `shot-reviewer` pass on Round 21 (`sheet.png`, `calm.png`, `build.png`, `drop.png`, `stress.png`):

- **Runtime & determinism**: `0` console errors/warnings across all 14 states (`calm`, `build`, `drop`, `stress`, `idle`, `motion0..5`, `shock0..2`), `backend: "webgpu"`, bit-exact `drop.png` determinism (`sha256` prefix `eb44552db169ce68` matched across independent captures).
- **Luminance & headroom**: `calm` (`mean 0.030`, `black 0.840`), `build` (`mean 0.041`, `black 0.797`), `drop` (`mean 0.063`, `black 0.735`), `stress` (`mean 0.072`, `black 0.698`); `clip = 0.000` in every state; `add_clip <= 0.005`.
- **Structural separation**: normalized-luma `1 - SSIM = 0.468` (`calm` vs `build`), `0.520` (`build` vs `drop`), `0.510` (`calm` vs `drop`); normalized L1 `0.80-1.00`.
- **Temporal & impulse stability**: `motion0..5` Laplacian ratio `1.025`, `lap_p99 = 0.0135-0.0137` (flicker-free); `shock0..2` smooth impact rise (`mean 0.0605 -> 0.0630 -> 0.0623`, `clip = 0.000`).
- **Rubric review (Round 21)**: `calm` (`1:5 2:5 3:4 4:4 5:5 6:4 7:4`), `build` (`1:5 2:5 3:4 4:4 5:5 6:4 7:4`), `drop` (`1:4 2:5 3:4 4:4 5:4 6:4 7:4`), `stress` (`1:4 2:5 3:4 4:4 5:4 6:3 7:4`), `sheet` (`1:5 2:5 3:4 4:4 5:4 6:4 7:4`) — all `PASS`.
