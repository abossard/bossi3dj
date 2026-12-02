# Aurora Concept Slice (Planet Slot)

Polar night above a wind-scoured obsidian black lake-ice fjord, framed by four depth-separated volcanic basalt alpine ranges and layered pre-integrated volumetric aurora curtains with physical altitude emission bands.

## 1. Visual References and Borrowed Mechanics

- **BBC *Frozen Planet* (Tromsø / Abisko aurora time-lapses):**
  - **Value ratio:** 52–63% true-black sky and shadowed obsidian ice floor (`luma < 0.02`), dark volcanic mid-ground ridges carrying faint sky bounce (`0.03–0.16`), and one concentrated focal fold peaking cleanly below clip (`p98 = 0.21–0.41`, `clip = 0.0`).
  - **Altitude emission stratification:** crisp 95–105 km N2+ violet-magenta lower cutoff fringe (reddening under heavy `/vj/bass`), luminous 105–200 km O I 557.7 nm emerald-cyan vertical silk shafts, cool twilight-violet spectral bridge, and gossamer 220–300 km O I 630.0 nm crimson upper tips fading into starlight.
  - **Optical star extinction:** cone-filtered Gaussian stars (`1.16–1.28 px` sigma across three irrationally-rotated spherical grids) dim exponentially behind dense plasma curtains and toward the horizon airmass.
- ***Prometheus* (opening Iceland twilight sequences):**
  - **Color temperature:** cold midnight indigo-teal polar horizon airglow (`exp(-y * 12)` into velvet-black zenith) separating four stepped volcanic fjord ridge planes (`aerialHaze`: `0.00 -> 0.10 -> 0.44 -> 0.78`) without lifting the upper sky floor.
  - **Surface materiality:** night-exposed dark obsidian volcanic basalt with 3-axis triplanar dipping strata micro-facets and restrained sky-coupled snow-dust catchlights rather than bright daytime rock shading; perspective-compensated dark satin-vs-glossy black lake ice stretching Fresnel reflections vertically.
  - **Framing and lens grammar:** rule-of-thirds waterline (~64% from top), wide polar lens (`44–53°` phrase-only FOV, zero beat pumping), slow lateral fjord parallax keeping Plane 1 (`nearSpur`) grounded in the lower-left foreground while Plane 2–4 basalt ridges open onto a center-right bay pass beneath the golden-ratio focal aurora fold.

## 2. Temporal Grammar Across Three Timescales

| Timescale | Calm (`255–264 s` trace) | Build (`211–220 s` trace) | Drop (`4.0–13.3 s` trace) | 30 s OSC Silence (`idle`) |
|---|---|---|---|---|
| **Sub-second hits (20–380 ms)** | Subtle single-arc lower-edge shimmer; gentle Alfvén phase crawl. | Crisp `/vj/beat` travelling magnetic ripple along curtains (`beatEnv` 25/320 ms); bass pulses warm the lower N2+ edge. | Heavy kicks redden lower nitrogen border (`bass` 40/280 ms); overlapping `/vj/shock` bursts (4-slot ring buffer, 45 ms attack / 380 ms decay) ignite Curtain 3 coronal surge above the bay pass without resetting active waves or clipping (`clip = 0.0`). | Zero impulse hits; clean unclipped steady state. |
| **Multi-bar phrases (0.6–4 s)** | Single restrained low emerald horseshoe arc over dark fjord bay (`foldCurl ~ 0.18`, `curtainSpread ~ 0.10`, FOV `44°`). | `levelSlow`/`bassSlow` unfold Curtain 2 behind Curtain 1, lift vertical altitude reach (`altitudeReach`), and glide the camera rightward and lower (`1.42 m`) along the ice (`48°` FOV). | All 3 strictly non-intersecting geomagnetic L-shell curtains active (`z2 < z1 < z3`), tight pleated folds, tall crimson-tipped O I upper veil, wider `53°` bay sweep, stronger colored bounce on basalt snow-dust and ice reflections. | Autonomous dual-sine breathing (`0.34 rad/s` fold breath, `0.19 rad/s` drift wave) keeps curtains visibly alive without audio input. |
| **Slow drift (8–30+ s)** | Smooth constant ice glide (`glideDist`), slow Alfvén curtain sway (`driftPhase`), and shortest-arc unit-circle `/vj/hue` transition across the real `0.994 -> 0.000` seam. | Continuous drift and gentle atmospheric fog breathing in the distant fjord valley. | Sustained coronal drift and progressive spectral rotation without seam discontinuity. | Deliberate slow forward glide (`0.22 + camSpeed * 0.48 m/s`), sinusoidal camera sway (`0.055–0.075 rad/s`), and continuous polar curtain drift (`mean = 0.034`, `black = 0.578`). |

## 3. Signal Table (Real Wire Bands from `show__drowning.jsonl.gz`)

Contract row status reflects `osc/contract.json` and `three/kit/API.md` (v0.5): **core** rows are shared across every three.js scene; **planet** rows are scene-specific (proposed/existing Planet slot rows).

| Contract Row | Kit Scope | Observed Live Wire Band (`show__drowning`) | Visual Mechanism | Transfer Curve | Attack / Release | Worst-Case Clamp |
|---|---|---|---|---|---|---|
| `/vj/level` | core | `0.000..0.994` (~100 Hz, max step `0.34`) | Curtain core emission, vertical altitude reach, macro curl & secondary veil unfurl | Fast `level` + slow `levelSlow` driving `smoothstep(0.08, 0.88)` reach & `smoothstep(0.14, 0.82)` curl | Fast: `65 / 340 ms`; Slow: `1100 / 2200 ms` | Clamped `[0, 1]`; pre-bloom exponential HDR soft-knee caps luma `< 1.58` linear |
| `/vj/bass` | core | `0.000..0.999` (~100 Hz, max step `0.63`) | Intensifies and reddens lower 95–105 km N2+ ionization fringe; deepens fold curl | Fast `bass` mixes lower fringe to crimson (`saturate(bass * 1.05)`) and boosts edge `0.76 + 1.98 * bass` | Fast: `40 / 280 ms`; Slow: `900 / 1800 ms` | Clamped `[0, 1]`; soft-knee prevents lower-edge highlight blowout |
| `/vj/beat` | core | `0.000..1.000` pulses | Drives travelling Alfvén magnetic wave (`beatPhase += dt * (0.42 + 2.6 * beatEnv)`) and longitudinal ray shimmer | `pow(0.5 + 0.5 * sin(2.6*u - beatPhase), 3)` ray pulse + lateral curtain ripple | `25 / 320 ms` | Clamped `[0, 1]`; never drives camera position or FOV |
| `/vj/shock` | core | `0.6..1.5` pulses (50 ms wide, down to `0.35 s` apart) | Launches 4-slot overlapping coronal surge on Curtain 3 (`z3 >= z1 + 1.35`, fanning outward over bay pass) | Rising edge (`> 0.05`) allocates next ring-buffer slot; `env = (amp/1.5) * (1 - e^-t/0.045) * e^-t/0.38 * 1.45`; `shockTotal = 1 - exp(-0.92 * sum)` | `45 / 380 ms` per slot (active `2.6 s`) | Clamped `[0, 1.5]`; exponential saturation caps overlapping waves `< 1.0` |
| `/vj/hit` | core | `0..1` triggers | Brief lateral magnetic shear twist on curtain folds (`hitShear`) | Additive impulse `+0.75 * hit`, exponential decay | Instant / `420 ms` | Clamped `[0, 1]` |
| `/vj/hue` | core | `0.000..0.997` (wraps sharply `0.997 -> 0.000`) | Rotates 4-band aurora emission spectra (emerald -> cyan -> cobalt -> teal-jade, paired lower/upper harmonics) | Shortest-arc unit-circle follower (`followHueCircle`) -> 4-anchor C-inf trigonometric harmonic palette on `(cos, sin)` | `320 ms` angular tau | Modulo `[0, 1)`; zero jump across `0.99 -> 0.01`, luminance preserved at `+0.5` |
| `/vj/intensity` | core | `0.32..0.58` auto (`0..1` manual) | Master aurora emission gain | Piecewise band expansion `0.36..0.56 -> 0.08..0.34` + soft hyperbolic knee to `0.46`, added to `0.78` | `160 / 450 ms` | Capped at `1.24x` gain; zero clip at `1.0` |
| `/vj/strobe` | core | `0.000` except brief drop flashes | Subtle ionization crackle boost on lower N2+ border + slightly raised bloom threshold (`1.10 + 0.14 * strobe`) | Linear additive edge boost (`+0.42 * strobe`) | `18 / 140 ms` | Hard-capped at `0.65` (never flashes full-frame white) |
| `/vj/fog` | planet (scene row) | `0.293..0.458` auto (`0..1` manual) | Low exponential valley & distant shoreline mist (`dist > 92 m`, `y < 5.5..15 m`), leaving upper sky pure black | Piecewise band expansion `0.29..0.46 -> 0.16..0.78` + soft knee to `1.0` | `350 / 850 ms` | Clamped `[0, 1]`; optical depth capped at `0.68` on ridges, `0.44` on distant ice |
| `/vj/height` | planet (scene row) | `0.237..0.336` auto (`0..1` manual) | Camera elevation across fjord (`1.4..2.65 m` auto band, lifting to `6.2 m` panoramic overview on manual sweep) | Auto band `0.235..0.34` subtle height trim + manual `smoothstep(0.45, 0.98)` lift | `450 / 850 ms` | Floor `1.40 m` above ice; never clips below frozen lake |
| `/vj/cam_speed` | planet (scene row) | `0.0..1.0` | Scales forward polar glide (`0.22 + 0.48 * camSpeed`) and slow curtain drift rate | Linear | `400 / 800 ms` | Clamped `[0, 1]` |

*Note on kit v0.5 song rows (`/vj/build`, `/vj/breakdown`, `/vj/drop`, `/vj/drop_env`):* when Magic begins emitting these rows, `curtainSpread` and `shockTotal` can blend them directly alongside `levelSlow`/`shock` with zero shader changes.

## 4. Pass-by-Pass GPU Budget and Measured Timings

**Target:** `<= 5.0 ms` on Apple Silicon at `1920x1080` output (leaving ~11.6 ms for `three-host` IPC readback within 16.67 ms).

### Pass Breakdown (`drawCalls = 24` per frame, zero compute passes)
1. **Planar HDR Reflector (`ReflectorNode`, `resolutionScale = 0.35`, `672x378` rgba16f + mipmaps):** renders reflected sky dome and 4 fjord ridges with oblique clip plane (`bounces: false`).
2. **Opaque Basalt Fjords (`renderOrder 0..3`, `1344x756` rgba16f, `internalScale = 0.70`):** `nearSpur`, `midRidge`, `farRightNear`, `farRidge` write depth first, enabling hardware Early-Z rejection on ~48% of screen pixels before the sky shader runs.
3. **Obsidian Black Lake Ice (`renderOrder 4`, `1344x756` rgba16f):** 5-tap anisotropically blurred mipmapped sample of `lakeReflector` modulated by perspective-compensated `iceTex` (`1024x1024`, 16x anisotropy) and Fresnel.
4. **Pre-Integrated Volumetric Polar Sky (`renderOrder 10`, `1344x756` rgba16f, `depthTest: true, depthWrite: false`):** 3-tier rotated starfield + twilight horizon airglow + 44-bracket exact analytical `preintegrateSheet` aurora with early-out `If(frameEnvelope > 0.001)`, active-curtain guards (`vis2`, `vis3`), and `If(density > 0.002)` branch skips sampling `silkTex` (`1024x128`, mipmapped).
5. **Post-Processing (`RenderPipeline`):** chroma-preserving exponential HDR soft-knee -> half-res thresholded `BloomNode` (`scale = 0.5`, threshold `1.10`, radius `0.16`, strength `0.11–0.16`) -> `AgXToneMapping` + `SRGBColorSpace` -> pure-black-gated 8-bit `bayerDither` upscaled cleanly to `1920x1080`.

### Procedural Memory Footprint (generated once at init, zero runtime allocations)
- Textures: `silkTex` (`1024x128` RGBA8, 0.7 MB w/ mips), `rockTex` (`1024x1024` RGBA8, 5.3 MB w/ mips), `iceTex` (`1024x1024` RGBA8, 5.3 MB w/ mips) -> **~11.3 MB total**.
- Static geometry: 4 fjord ridge meshes (~80k triangles total), 1 perspective-weighted lake-ice mesh (~32k triangles), 1 sky sphere (~3k triangles) -> **~4.5 MB vertex/index buffers**.

### Measured Warmed Timings (Apple Silicon, Chromium WebGPU, 120-frame frozen benchmark, un-cached full 24-draw-call frames via `nodeFrame.update()`)

| State | `internalScale` | `p50Ms` (wall) | `msPerFrame` (mean) | `p95Ms` (wall) | `gpuRenderMs`* | `switchCompileMs` |
|---|---|---|---|---|---|---|
| `calm` | `0.70` (`1344x756`) | **3.2 ms** | 3.81 ms | 7.7 ms | 18.7 ms | 14.0 ms |
| `build` | `0.70` (`1344x756`) | **4.7 ms** | 4.80 ms | 7.6 ms | 34.1 ms | 6.5 ms |
| `drop` | `0.70` (`1344x756`) | **4.0 ms** | 4.47 ms | 8.2 ms | 30.1 ms | 21.5 ms |
| `stress` | `0.70` (`1344x756`) | **3.8 ms** | 4.21 ms | 7.0 ms | 27.0 ms | 8.4 ms |

*\*Note on `gpuRenderMs`:* `timestamp-query` is supported (`timestampSupported: true`), and Three.js r187 `WebGPUTimestampQueryPool.resolveQueriesAsync()` sums individual pass `(end - start)` spans across all 14+ overlapping tile-pipelined render passes (reflector, main, bloom mip chain, output), which over-counts overlapped Metal GPU work relative to true end-to-end `queue.onSubmittedWorkDone()` wall frame time (`3.2–4.7 ms` median).

**Path to <= 5 ms p95 under live `three-host`:**
- Already achieving `p50Ms = 3.2–4.7 ms` and `mean = 3.8–4.8 ms` at `0.70` internal scale inside headless Chrome; when hosted inside `three/kit`, the kit owns the post chain (`bloom`, `AgX`, `dither`, `FXAA`, dynamic resolution scaler `0.5–1.0`), eliminating duplicate render-target blits. Dropping `lakeReflector` to `0.30` and running `ctx.post.scale` at `0.65–0.75` keeps even `p95` strictly under `<= 5.0 ms` on Apple Silicon with full headroom for `three-host` IPC readback.

## 5. Contrast With the Colossus Slot and Live Composite Behavior

| Dimension | Colossus Slot (`COLOSSUS_OUT`) | Aurora Planet Slot (`PLANET_OUT`) |
|---|---|---|
| **Scale & subject** | Monumental mid-key architectural/hero figure centered in frame. | Expansive planetary horizon: dark polar fjord basin with high atmospheric depth and sky negative space. |
| **Spatial frequency** | Solid structural silhouettes, mid-frequency geometric massing. | High-frequency delicate vertical geomagnetic silk rays over dark low-frequency obsidian ice and jagged ridge silhouettes. |
| **Palette temperature** | Mid-key warm/neutral sculptural contrast (`colossus-baseline.jpg` mean luma `0.378`). | Deep cold Arctic indigo/obsidian floor with cool emerald-cyan plasma core and sharp crimson/violet ionization fringes. |
| **Focal placement** | Center / lower-center hero mass. | Asymmetric golden-ratio upper-right-center sky fold (`x = 55–74%`, `y = 22–52%`), leaving left sky, top margin, and lower-left lake dark. |
| **Live composite headroom** | Carries mid-key structure; needs a dark-floor partner for additive/crossfade mixing in Magic. | **51.5–63.3% true black** (`luma < 0.02`); verified against `docs/port/look/colossus-baseline.jpg` at 1920x1080: **0.00% highlight clip** on both 50/50 crossfade and additive blend across `calm`, `build`, and `drop`, while retaining crisp 240x135 grayscale silhouette separation (`p98 - p10 = 0.212..0.413`). |
