# Concept 1: Monolith Weather

A colossal chamfered brutalist storm-gate citadel stands inside bounded forward-projected volumetric weather. One low hard key sun and a sweeping raking sculptural key slice shadow-occluded light shafts through a kinetic central chasm and perforated sky-bridge onto a dark basalt causeway. Optical mechanics draw from Greig Fraser (*Dune*), Roger Deakins (*Blade Runner 2049*), and Tarkovsky (*Stalker*).

## Optical and spatial mechanics

- **Lighting ratio and tone curve**: Linear HDR with `AgXToneMapping` (`exposure = 1.02`). Key-to-rim ratio exceeds 4 stops (`~24:1` to `60:1`), dropping shadow planes into deep obsidian while chamfered ridges and vertical flutes hold clear 3-value separation (`key / mid / shadow`).
- **OKLCH palette**: Narrow desaturated sandstone-ochre dust light (`L 0.62..0.88`, `C 0.044..0.050`, `h 68°..78°`) over dark board-formed basalt concrete (`L 0.08..0.18`, `C <= 0.01`, cool slate rim fill at `h 225°`). Measured hue spread is `1.4°..3.9°` and `p95` chroma is `0.044..0.050`, well separated from Planet's aurora (`29.4°`, `C95 = 0.080`).
- **Black floor, lit area, and perimeter discipline**: Every frame keeps `p1 = 0.0000`, `p5 = 0.0000`, `0.00%` clipped white (`Y >= 0.98`), and exact `0.0000` luminance across all 20-pixel frame borders (bottom, top, left, right). Dark pixels (`Y < 0.05`) hold `84.0%` (`idle`), `81.7%` (`build`), `79.5%` (`drop`), and `80.0%` (`hero`), leaving open negative sky around and above the 134.5 m crown. `drop` reaches `p99 = 0.935` with `0.00%` clipping.
- **Multi-scale cues**: Macro 134.5 m asymmetrical twin-tower citadel with a perforated 4-pier sky-bridge and kinetic central sluice monoliths; meso 4-ring chamfered geometry (`45°` bevels on all 12 edges), recessed vertical flutes, grounded flanking monolith pistons, recessed inner-chasm cathedral spine ribs, tiered sanctuary stairs, 14.5 m threshold pylons, and receding pairs of 4.2 m sentinel obelisks (`1:32` height ratio); micro 11 m primary concrete pour seams, 3.67 m formwork lines, under-seam weathering, and multi-scale roughness breakup (`0.50..0.95`).
- **Camera and optics**: Low-angle 34 mm to 29 mm equivalent perspective (`40.1°..44.8°` vertical FOV, `y = 3.8..7.8 m`, `z = 97..123 m`) framing the full crown with 15% to 20% headroom. Heavy vantage shifts track continuous OSC pressure, dry clarity, and damped spring-mass shock recoil (`omega0 = 13.5 rad/s`, `zeta = 0.42`).

## Live-mix behavior with Planet

Measured against real Planet plate `scenes/planet/concepts/aurora/shots/build.png`:

- **`additive`**: Forward-only volumetric shafts and a narrow wet-basalt reflection channel (`specularIntensityNode = 0` outside the central trench) add `0.22%` (`idle`), `0.09%` (`build`), `1.01%` (`hero`), and `3.77%` (`drop`) clipped pixels over Planet alone (budget `< 5%`), preserving Planet's aurora and lower reflection.
- **`luma key` (threshold `0.04`)**: Aperture-projected forward shafts and a post-bloom sky-floor toe eliminate outer sky halos and ground bands. Background haze leak stays at `0.11%..0.29%` across all four slices (budget `< 1%`), with bottom-20% coverage reduced from `72.7%` in Round 1 to `16.5%..26.9%`.
- **`crossfade`**: Strong vertical monolithic mass (`Sobel V/H = 1.53..2.13` vs Planet `0.75`, `FFT macro = 3.69..31.27`) and narrow ochre monochrome separate cleanly from Planet's horizontal green-magenta sky.
- **`hard cut`**: One readable silhouette at `240x135` pre-bloom (`vStd = 0.098..0.215`, `vSpan = 0.290..0.631`) lands cleanly on cut.

## Causal OSC grammar across a song

A pure calculation (`computeWeatherRig(sig)`) maps conditioned `shared/signal.js` outputs directly to architecture, sun azimuth, fog ceiling, and camera vantage with zero state-name branching:

- **`idle` (`264.50 s`)**: Quiet floor (`sustainedMass = 0.068`, `coiledPressure = 0.067`, `impactEnergy = 0.017`). Sluice gap closes to `1.91 m`, grazing left side-key (`-70°`) carves the west flutes while the east flank drops into obsidian, and mist stays at a quiet whisper (`84.0%` dark).
- **`build` (`220.45 s`)**: Rising `/vj/fog` (`fogDrive = 0.725`, `fogSlope = 0.784`) and `coiledPressure = 0.789` swell the wind-sheared storm-mist ceiling to `69.0 m`, clamp the sluices to a `1.41 m` slit, lift grounded flanking pistons `+13.0 m`, and swing lighting to the right flank (`rakeAz = +59°`, `sunAz = +27°`) from a left-offset approach (`camX = -18.7 m`).
- **`drop` (`220.76 s`)**: Peak `/vj/shock` (`1.50`, `shockEnv = 1.185`, `impactEnergy = 1.000`, `intensityDrive = 0.982`) slams sluices wide open (`10.30 m` half-gap) to expose recessed inner cathedral ribs, drops pistons `-9.0 m`, pulls the camera low and dead-center (`camY = 3.8 m`, `z = 97.3 m`, `FOV = 44.8°`), and drives triple vertical chasm shafts, triple sky-bridge embrasure rays, and an expanding basal dust shockwave ring.
- **`hero` (`70.18 s`)**: Sustained full energy (`sustainedMass = 0.844`, `bassSlow = 0.912`) in dry air (`fogDrive = 0.172`) drops the fog ceiling to `14.8 m`, glides the camera to a right 3/4 architectural vantage (`camX = +29.5 m`), and slices a translucent diagonal sunbeam across the shadowed chasm.
- **Anti-repetition drift**: Four incommensurate sinusoids (`17.31 s`, `29.73 s`, `47.17 s`, `73.89 s`) integrated by `/vj/cam_speed` shift wind-sheared dust decks, sun azimuth, and vantage continuously so no 20 s window repeats.

## Proposed OSC rows

| Address | Status | Wire | Curve | Time constant / damping | Class | Target mechanism |
|---|---|---|---|---|---|---|
| `/vj/level` | Shared (`contract.json`) | `0..1` | Linear | `25 / 180 ms` (fast); `450 / 1350 ms` (slow) | Fast + slow | Sustained mass, key light, dry clarity, sluice aperture |
| `/vj/bass` | Shared | `0..1` | Linear | `18 / 160 ms` (fast); `350 / 1150 ms` (slow) | Fast + slow | Inner chasm bounce and sustained mass |
| `/vj/beat` | Shared | `0..1` | Linear | `10 / 180 ms` | Trigger env | Subtle inner-chasm bounce pulse (`+12%`) |
| `/vj/shock` | Shared | `0..1.5` | Rising edge > `0.25` | `8 / 480 ms` + spring (`13.5 rad/s`, `zeta 0.42`) | Trigger | Sluice breach, piston drop, basal dust shockwave, low push-in |
| `/vj/strobe` | Shared | `0..1` | Linear | Peak hold / `160 ms` rel | Trigger | Clamped chasm shaft flash |
| `/vj/fog` | Shared | `0..1` | Remap `0.33..0.45` | Slew `0.12 / s` | Slow | Storm-mist ceiling (`14.8..69.0 m`) and cloud density |
| `/vj/intensity` | Shared | `0..1` | Remap `0.40..0.58` | Slew `1.2 / s` | Slow | Impact breach blend and shaft scatter |
| `/vj/cam_speed` | Shared | `0..1` | Remap `0.23..0.46` | Slew `0.8 / s` | Slow | Drift integration, wind advection, camera pull-in |
| `/vj/height` | Shared | `0..1` | Remap `0.24..0.34` | Slew `0.25 / s` | Slow | Low-angle camera elevation (`3.8..7.8 m`) |
| `/vj/hue` | Shared | `0..1` | Bounded `±9°` OKLCH | Circular unwrap | Slow | Subtle ochre-sandstone dust hue shift |
| `/vj/shaft_angle` | Proposed (Colossus) | `0..1` | Map `-0.95..+0.75 rad` | Slew `0.15 rad/s` | Slow | Performer azimuth sweep of backlighting shafts |
| `/vj/cleft_open` | Proposed (Colossus) | `0..1` | Smoothstep | Slew `0.4 / s` | Slow | Performer override for kinetic sluice half-gap (`1.2..10.3 m`) |

## Signature technique and GPU budget at 1080p on Apple Silicon

- **Signature technique**: Half-resolution (`0.5x`) `HalfFloat` TSL volumetric raymarch (`28` jittered steps inside an analytic AABB forward of the monolith plane, skipping empty sky rays completely) using fast 2-octave 3D gyroid turbulence, Henyey-Greenstein forward scattering (`g = 0.76`), monolith-plane aperture projection, and 14 analytical tapered-prism occluders (matching moving sluices, inner chasm ribs, and sky-bridge piers). A 2-pass half-res separable depth-aware bilateral blur removes all stepping and dither grain before a 5-tap depth-aware upsample and tight restrained bloom (`threshold = 1.32`, `radius = 0.14`, `strength = 0.06..0.16`).
- **Measured telemetry (`out/telemetry.json`, WebGPU `apple/metal-3`)**:
  - Passes: `6` beauty (`scene + 2048px/1024px PCF shadows`, `0.5x vol march`, `0.5x bilateral H`, `0.5x bilateral V`, `full-res depth-aware composite`, `tight bloom`); `5` value (no bloom).
  - Geometry and calls: `38` draw calls (`14` in value), `19,998` triangles (all chamfered 4-ring bevelled prisms), `5` geometries, `21` textures, `5` meshes/instances, `28` raymarch steps.
  - Warm-loop timing (10 frames post-compile, indicative on a shared loaded machine): **`1.4..2.2 ms`** median at full `1920x1080` (down from `26.7..46.8 ms` in Round 1) and **`0.7..1.1 ms`** at `480x270`, comfortably below the ~5 ms live VJ budget even at full 1080p.

