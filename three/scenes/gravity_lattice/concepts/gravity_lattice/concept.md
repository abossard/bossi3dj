# Concept 3: Gravity Lattice

Vast brutalist architectural abyss of `32,768` GPU-instanced chamfered monolithic slabs viewed steeply from far below, organized into 10 soaring stepped cathedral piers framing an ink-black negative-space canyon. Rendered in strict obsidian-graphite monochrome with one razor-thin OKLCH cobalt-indigo datum light plane, rigid tectonic bay stepping under coiled pressure, and tiered damped ballistic fracture waves on `/vj/shock`. Mechanics drawn from Ryoji Ikeda, Tarik Barri, and *Inception*.

## Optical and spatial mechanics

- **Lighting ratio & tone curve**: Linear HDR with `AgXToneMapping` (`exposure = 1.08`). Unified TSL Cook-Torrance GGX PBR shader drives both intact piers and sheared mid-air blocks with identical brushed obsidian-basalt albedo (`0.014..0.132`), multi-scale 3D noise roughness breakup (`0.26..0.66` on faces, `0.14..0.28` on 45° chamfers), and subtle board-form micro-normal relief. A strongly side-raking high-left silver key light (`4-stop` chiaroscuro against recessed cavity shadows) and a 3:1 opposite canyon bounce carve bold vertical relief, while deep canyon-floor occlusion and lateral/distance extinction drop outer flanks and zenith to pure `#000000`.
- **OKLCH palette**: Strict achromatic obsidian-graphite architecture (`C = 0.00`) accented by **one** razor-thin horizontal datum light plane in cold electric cobalt-indigo (`L 0.68`, `C 0.18`, `h 264° ± 8°`). Nearest-point area-line light math drives physical directional cobalt diffuse and GGX specular bounce onto nearby chamfers plus a crisp 3D intersection trace along `y = planeY`. Measured OKLCH hue spread is `3.1°..3.7°` (`C95 = 0.027..0.047`), avoiding aurora green, aurora magenta, and white-hot orange.
- **Black floor, lit-area & negative space**: Pure black central sky chasm and outer abyss (`p1 = 0.0000`, `p5 = 0.0000` on all 4 slices). Dark pixels (`Y < 0.05`) occupy `81.5%` (`idle`), `82.8%` (`build`), `78.3%` (`hero`), and `76.9%` (`drop`). `drop` peaks at `p99 = 0.729` with `0.00%` clipped white (`< 3%` gate) under restrained high-threshold bloom (`threshold = 1.34`, `radius = 0.18`, `strength = 0.20..0.40`).
- **Multi-scale cues**: Macro 10 monumental stepped 300 m brutalist piers framing a 46 m-wide central sky canyon (`FFT macro = 2.51..5.77`, `Sobel V/H = 1.76..2.49` vs Planet's `0.63`); meso paired architectural ribs (`iz % 4 < 2`), recessed gallery shadow floors every 12 tiers, high-altitude setbacks, and outer buttresses tucked behind primary piers with zero foreground corner spill; micro 44-triangle physical 45° chamfered slab geometry with exact inverse-transpose bevel normals and horizontal joint seams.
- **Camera & optics**: Extreme upward low-angle architectural lens (`54°` vertical FOV, camera near `y = -70 m`, `z = 52 m` gazing up to `y = +60 m`, `z = -52 m`) giving dramatic three-point vertical convergence. Slow multi-period drift and damped vertical shock recoil.

## Live-mix behavior with Planet

Tested against real Planet plate `scenes/planet/concepts/aurora/shots/build.png`:

- **`additive`**: Deep obsidian piers and wide black vertical canyon add only `0.67%` (`idle`), `0.62%` (`build`), `1.27%` (`hero`), and `1.39%` (`drop`) clipped pixels over Planet alone (budget `< 5%`), framing Planet's horizon and aurora inside the central chasm.
- **`luma key` (threshold `0.04`)**: Depth-gated bloom (`sceneDepth >= 0.9999`) and crisp linear floor transition keep background leak at `0.00%..0.06%` across all 4 slices (budget `< 1%`). Aurora curtains pass straight through the ink-black canyon behind the cobalt datum line.
- **`crossfade`**: Vertical edge dominance (`V/H = 1.76..2.49`) and monochrome + single cobalt datum line stay orthogonal to Planet's wide horizontal curves.
- **`hard cut`**: Unmistakable twin-canyon cathedral silhouette and horizontal datum slice read cleanly at `240x135` pre-bloom (`vStd = 0.124..0.186`, `vSpan = 0.369..0.545`).

## Causal OSC grammar across a song

Pure OSC-to-rig transfer math lives in `transfer.js` (zero slice-name branching), consuming 5 s causal replays of `docs/port/osc/show__drowning.jsonl.gz` through `shared/signal.js`:

- **`idle` (`264.50 s`)**: `sustainedMass = 0.068`, `coiledPressure = 0.067`, `shockEnv = 0.0`. All 32,768 chamfered slabs lock straight into austere twin piers with clear 3-value chiaroscuro (`Z1 = 3.1%`, `Z2 = 11.8%`, `Z3 = 3.6%`); the single cobalt datum plane rests low in the chasm (`y = 1.3 m`) as one crisp focal point.
- **`breakdown` / `build` (`220.45 s`)**: High `coiledPressure = 0.789` and `fogSlope = 0.784` slide discrete architectural bay layers rigidly out of alignment (`tectonicShear = 7.76 m`), casting deep cantilevered overhang shadows while lifting the cobalt datum plane high up the canyon (`y = 44.4 m`).
- **`hero` (`70.18 s`)**: Peak `sustainedMass = 0.844` and `bassSlow = 0.912` drive strong raking silver key illumination across the full height of the straight fluted piers (`p99 = 0.701`), with the datum plane centered (`y = 29.9 m`) and moderate `0.60` groove shocks producing crisp micro-piston recoil on inner ribs.
- **`drop` (`220.76 s`)**: Track-max `1.50` `/vj/shock` (`impAge = 0.133 s`) fires a finite-speed (`520 m/s`) radial fracture wave from the datum-plane canyon core (`y = 20.4 m`). Selective inner-canyon bays detach in tiered motion hierarchy: heavy chamfered monolith blocks tumble near the walls while slimmer vertical shards trail further inward, leaving an open black central axis and clean bottom perimeter before magnetically re-stacking.
- **Anti-repetition drift**: Incommensurate periods (`17.31 s`, `29.73 s`, `47.17 s`, `73.89 s`) integrated from `/vj/cam_speed` modulate camera sway, datum altitude, and datum laser micro-tick phase so no 20 s repeats.

## Proposed OSC rows

| Address | Status | Wire | Curve | Time constant / damping | Class | Target mechanism |
|---|---|---|---|---|---|---|
| `/vj/level` | Shared (`contract.json`) | `0..1` | Linear | `25 / 180 ms` (fast); `450 / 1350 ms` (slow) | Fast + slow | Monochrome raking key & datum plane elevation |
| `/vj/bass` | Shared | `0..1` | Linear | `18 / 160 ms` (fast); `350 / 1150 ms` (slow) | Fast + slow | Subtle tectonic bay offset & canyon fill |
| `/vj/beat` | Shared | `0..1` | Linear | `10 / 180 ms` | Trigger env | Rhythmic signal conditioning input |
| `/vj/shock` | Shared | `0..1.5` | Rising edge > `0.25` | `520 m/s` wave + ballistic decay (`tau = 425 ms`) | Trigger | Tiered bay fracture, chamfered block tumble & re-stack |
| `/vj/strobe` | Shared | `0..1` | Linear | Peak hold / `160 ms` rel | Trigger | Specular bevel glint on sheared mid-air chamfers |
| `/vj/intensity` | Shared | `0..1` | Remap `0.40..0.58` | Slew `1.2 / s` | Slow | Cobalt datum core HDR energy & restrained bloom |
| `/vj/cam_speed` | Shared | `0..1` | Remap `0.23..0.46` | Slew `0.8 / s` | Slow | Autonomous drift & tectonic phase rate |
| `/vj/height` | Shared | `0..1` | Remap `0.24..0.34` | Slew `0.25 / s` | Slow | Camera abyss elevation (`-70..-63 m`) |
| `/vj/hue` | Shared | `0..1` | Bounded `±8°` OKLCH | Circular unwrap | Slow | Subtle cobalt-to-indigo accent hue trim |
| `/vj/plane_y` | Proposed (Colossus) | `0..1` | Map `-10..+85 m` | Slew `18 m/s` | Slow | Performer vertical sweep of the cobalt datum plane |
| `/vj/fracture_gain` | Proposed (Colossus) | `0..1` | Quadratic `x^2` | Slew `0.8 / s` | Slow | Scales ballistic shear reach & bay fracture threshold |

## Signature technique and GPU budget at 1080p on Apple Silicon

- **Signature technique**: `32,768` GPU-instanced 44-triangle chamfered monolithic slabs (`geometry.js`) in a single `InstancedBufferGeometry` draw call driven by one zero-CPU-loop TSL PBR + kinematics kernel (`scene.js`), separated from pure OSC transfer calculations (`transfer.js`), with depth-gated high-threshold bloom (`threshold = 1.34`).
- **Measured telemetry (`out/telemetry.json`, WebGPU `apple/metal-3`)**:
  - Passes: `2` (`single instanced chamfered slab + datum plane pass`, `5-mip depth-gated bloom`).
  - Geometry & calls: `28` draw calls total (`1` instanced lattice draw call for `32,768` slabs + `1` additive datum plane quad + bloom mips), `1,441,809` triangles, `3` geometries, `13` textures, `32,768` active instances, `0` raymarch steps.
  - Warm-loop timing (10 frames post-compile): **`1.2..1.5 ms`** median at native `1920x1080` (`0.7..1.5 ms` at `480x270`). **Caveat**: measured on a shared loaded machine while sibling workers render, so numbers are indicative rather than an authoritative show fps; full native 1080p still sits well below the ~5 ms live render target.
