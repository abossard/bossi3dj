# Concept 2: Tectonic Wake

A 48 m carved volcanic-basalt Colossus towers above a pitch-black chasm, framed from a low ruined Shrine cliff overlook where a 1.75 m cloaked Wanderer locks the scale. Three primary 3D tectonic fault canyons cleave the calm dark obsidian torso, breathing crimson under sustained bass pressure and splitting physically wider into incandescent ember-gold on `/vj/shock`. Optical grammar draws from *Prometheus*, Ash Thorp's title work, and *Annihilation*.

## Optical and spatial mechanics

- **Lighting ratio and tone curve**: Linear HDR with `AgXToneMapping` (`exposure = 1.08`), GGX microfacet specular (`F0 = 0.042`, matte-satin roughness `0.44..0.82`), 10-step soft analytic SDF self-shadowing, and 3-tap SDF ambient occlusion. A high 3/4 raking silver-graphite key and thin grazing Fresnel rim light (`pow(1 - N·V, 3.8..4.8)`) separate the dark charcoal-obsidian planes (`Y ≈ 0.09..0.32`) from the literal `Y = 0.0000` ink-black void.
- **OKLCH palette**: Neutral volcanic graphite-obsidian (`C < 0.012`) paired with one narrow volcanic magma accent from deep crimson-garnet (`h ≈ 20°`) through fiery vermilion to a narrow ember-gold core strictly inside the fault throat. Measured `Hue°` stays within `5.6°..14.3°` (half to a quarter of Planet's `26.0°`), with `p95` chroma `0.011..0.077`, far from aurora green, aurora magenta, and broad white-hot orange.
- **Black floor, lit-area, and perimeter discipline**: Exact `Y = 0.0000` ink-black void and perimeter across all four slices (`p1 = 0.0000`, `p5 = 0.0000`, bottom-row and 16 px border `p99 = 0.0000`). Near-black area (`Y < 0.05`) covers `69.8%` (`idle`), `69.4%` (`build`), `68.2%` (`hero`), and `67.0%` (`drop`). `drop` peaks at `p99 = 0.874` with `0.00%` clipped white (`>= 0.98`). Smooth vertical abyssal extinction (`y = 10.6..13.4 m` on the torso, `7.5..8.7 m` below the Shrine cliff) eliminates bottom-edge cut-off.
- **Scale cues (macro, meso, micro)**:
  - **Macro**: Steep `+23°` upward worm's-eye camera (`45°` vertical FOV, `44 m` distance) looking past a foreground basalt Shrine overlook and a `1.75 m` cloaked Wanderer with staff toward a soaring crowned Colossus (`1 : 27` physical scale ratio, `1 : 4.2` head-to-shoulder proportion) with aerial depth attenuation across the `40..58 m` span.
  - **Meso**: Stepped cathedral-terrace shoulder pauldrons, carved stone Shrine steps, twin broken basalt obelisks, horizontal geological cliff strata, and three physically carved primary tectonic canyons (sternum heart fault, left clavicle/mantle shear fault, right pectoral/flank fault) leaving `46..59%` of lit stone calm.
  - **Micro**: Fine dry mineral basalt grain and anti-aliased pixel-footprint canyon lips (`aaW >= 1.75 * pxWorld`) with zero crack stipple aliasing.

## Live-mix behavior with Planet

Measured against real Planet plate `scenes/planet/concepts/aurora/shots/build.png`:

- **`additive`**: Dark neutral obsidian mass stays respectful over Planet's bright aurora while restrained high-threshold bloom (`threshold = 1.65`, `radius = 0.14`) stays strictly inside the silhouette (`surfaceMask` alpha). Added clip (`>= 0.99`) over Planet alone is `1.00%` (`idle`), `0.74%` (`build`), `1.62%` (`hero`), and `3.07%` (`drop`) (gate `< 5%`).
- **`luma key` (threshold `0.04`)**: Missed rays exit at literal `0.0000` and interior basalt shadows sit cleanly above `0.088` sRGB, yielding a 100% solid, hole-free Colossus over Planet with background leak `0.06%..0.79%` across all four slices (gate `< 1%`).
- **`crossfade`**: Strong vertical monumental silhouette (`Sobel V/H = 1.10..1.20` vs Planet `0.53`), narrow volcanic hue dispersion (`5.6°..14.3°`), and calm macro stone planes anchor Planet's wide horizontal aurora cleanly.
- **`hard cut`**: One unmistakable silhouette (crowned giant + central glowing heart rift + glowing recessed visor gaze) reads cleanly at 240 px (`vStd = 0.124..0.182`, `vSpan = 0.322..0.490`).

## Causal OSC grammar across a song

All parameters flow through one pure transfer function `computeRigState(sig, aspect)` stepped deterministically from 5 s slices of `docs/port/osc/show__drowning.jsonl.gz` via `shared/signal.js` (zero slice-name branching):

- **`idle` (`264.50 s`)**: `bassSlow = 0.029`, `coiledPressure = 0.067`, `shockEnv = 0.0`. High lunar key (`elev = 0.68`) sculpts calm dark obsidian; the three primary canyons stay tight (`0.138 m`) with only a faint ruby trace in the heart and visor.
- **`build` (`220.45 s`)**: High `coiledPressure = 0.789` and rising `fogDrive = 0.725` rotate the key light low and dim (`keyElev = 0.315`, `keyStrength = 1.30 -> lower rim`) while internal canyon heat (`emissiveDrive = 2.22`) widens the three faults into glowing crimson and casts warm volcanic bounce onto the brow overhang, Shrine obelisks, and Wanderer.
- **`hero` (`70.18 s`)**: High `sustainedMass = 0.844`, `bassSlow = 0.912`, and moderate `shockEnv = 0.559` lift the Colossus's head slightly, restore the crisp high 3/4 silver Rembrandt key, burn molten vermilion-amber along the primary canyons, and activate fine angular secondary shear branches (`branchDrive = 0.32`).
- **`drop` (`220.76 s`)**: `shockEnv = 1.185` (`shockAmp = 1.50`, `shockSpring = 0.904`, `impactEnergy = 1.0`) heaves the torso plates laterally, splits the carved 3D canyons wide (`0.695 m` + rising `shockWaveY` band), ignites all three angular secondary shear branches (`branchDrive = 1.0`), drives the canyon spine into incandescent ember-gold bloom, and applies a damped camera recoil surge.
- **Anti-repetition drift**: Four incommensurate autonomous drift oscillators (`17.31 s`, `29.73 s`, `47.17 s`, `73.89 s`) slowly shift camera yaw, distance, target height, and Colossus head gaze so no 20 s repeats.

## Proposed OSC rows

| Address | Status | Wire | Curve | Time constant / damping | Class | Target mechanism |
|---|---|---|---|---|---|---|
| `/vj/level` | Shared (`contract.json`) | `0..1` | Linear | `25 / 180 ms` (fast); `450 / 1350 ms` (slow) | Fast + slow | High Rembrandt key strength and elevation |
| `/vj/bass` | Shared | `0..1` | Linear | `18 / 160 ms` (fast); `350 / 1150 ms` (slow) | Fast + slow | Primary canyon aperture and deep magma heat |
| `/vj/beat` | Shared | `0..1` | Linear | `10 / 180 ms` | Trigger env | Grazing Fresnel rim specular pulse |
| `/vj/shock` | Shared | `0..1.5` | Rising edge > `0.25` | `8 / 480 ms` + spring-mass recoil + wave band | Trigger | Lateral plate heave, wide canyon split, shear branches, gold HDR core |
| `/vj/strobe` | Shared | `0..1` | Linear | Peak hold / `160 ms` rel | Trigger | Momentary canyon incandescent surge |
| `/vj/intensity` | Shared | `0..1` | Remap `0.40..0.58` | Slew `1.2 / s` | Slow | Impact energy scaling and restrained bloom strength |
| `/vj/fog` | Shared | `0..1` | Remap `0.33..0.45` | Slew `0.12 / s` | Slow | Aerial depth attenuation and coiled pressure lighting shift |
| `/vj/cam_speed` | Shared | `0..1` | Remap `0.23..0.46` | Slew `0.8 / s` | Slow | Autonomous camera drift phase rate |
| `/vj/height` | Shared | `0..1` | Remap `0.24..0.34` | Slew `0.25 / s` | Slow | Ground-level camera elevation on the approach ridge |
| `/vj/hue` | Shared | `0..1` | Bounded `±9°` OKLCH | Circular unwrap | Slow | Subtle crimson-to-amber volcanic tint shift |
| `/vj/rift_aperture` | Proposed (Colossus) | `0..1` | Map `0.10..0.75 m` | Slew `0.3 / s` | Slow | Performer control of baseline primary fault canyon width |
| `/vj/head_turn` | Proposed (Colossus) | `0..1` | Map `-0.4..+0.4 rad` | Slew `0.5 rad/s` | Slow | Performer steering of Colossus head gaze |

## Signature technique and GPU budget at 1080p on Apple Silicon

- **Signature technique**: Pure-analytic smooth-min/smooth-max faceted sculptural SDF raymarching in TSL (`54` bounded steps with zero 3D noise inside the march loop, tight bounding-sphere early-outs for both the Colossus and foreground Shrine/Wanderer, and adaptive step damping near carved fault walls), coupled with analytic C1-smooth triangular-fold 3D fault-plane canyons carved directly into the SDF, 10-step soft SDF self-shadowing, 3-tap AO, GGX PBR shading, and silhouette-masked high-threshold bloom (`threshold = 1.65`).
- **Measured telemetry (`out/telemetry.json`, WebGPU `apple/metal-3`, shared loaded machine)**:
  - Passes: `2` (`SDF raymarch quad`, `5-mip silhouette-masked bloom`; `1` pass in `value` mode).
  - Geometry and calls: `28` draw calls (`4` in `value`), `15` triangles (`3` in `value`), `2` geometries, `13` textures, `1` instance, `54` max raymarch steps (`0` steps on ~68% ink-black void rays).
  - Warm-loop median frame time (10 frames post-compile, indicative on loaded machine): **`15.6..16.4 ms`** at native `1920x1080` beauty (down from `23.5..40.9 ms` in Round 1) and **`0.7..0.9 ms`** at `480x270` value. Because raymarch fragment work scales linearly with pixel count, running the live Tauri host at `0.55x..0.65x` internal resolution (`~1056x594` to `1248x702`) lands directly on the ~5 ms live VJ frame budget.

