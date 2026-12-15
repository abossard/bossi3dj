   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:azure-devops-copilot-plugin:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-flow)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agenticdeck-gh-app-extensions:agenticdeck-canvas)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-wiki)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

## 1. What a top professional would do that the draft does not ask for

- **Design and test for live compositing, not just standalone stills.** Magic mixes Colossus with Planet via `additive`, `luma key`, `crossfade`, and `hard cut`. A volumetric fog scene (`Monolith Weather`) easily turns an additive mix into milky wash unless its lit-area fraction and black surround are strictly bounded; a luma-keyed scene fails if background haze sits above the key floor. A live-visuals technical director checks every concept composited against Planet before falling in love with a solo frame.
- **Ban hardcoded per-state visual shortcuts and drive the frames through the real causal OSC pipeline.** Setting `?state=drop` to swap parameters directly hides the hardest problem in VJ design: making a real, noisy 100 Hz stream (`/vj/bass`, `/vj/beat`, `/vj/shock` firing ~0.4/s with no `build`/`drop` enum on the wire) produce distinct `idle`, `build`, and `drop` imagery without strobing or collapsing all states into one average look. A pro runs real recorded OSC history windows through the scene's actual attack/release envelopes, slew limiters, and inertia.
- **Verify the pre-bloom, pre-grade value pass directly.** Asking for "value first at 240 px" as a prose rule without capturing the pre-bloom grayscale luminance pass invites hiding weak silhouettes and primitive programmer geometry behind bloom and color grading.
- **Engineer colossal scale deliberately in geometry and optics.** Procedural "kneeling giants" and "brutalist monoliths" look like tabletop miniatures unless camera height, focal length, aerial perspective, and a three-tier frequency hierarchy (macro primary silhouette, meso structural rhythm, micro grazing-light surface relief) are built into the geometry and lighting from frame one.
- **Instrument real GPU cost structure instead of estimating it in prose.** A still renderer lets an unshippable 128-step brute-force raymarcher look great in a PNG. A graphics TD logs exact draw calls, triangle/instance counts, render-target passes, raymarch step counts, and warm-frame timings from the live WebGPU runtime to prove the signature technique actually fits a 1080p 60 fps Apple Silicon budget.

## 2. The rawest material to start from

- **Raw 100 Hz show OSC stream (`docs/port/osc/show__drowning.jsonl.gz`) and `osc/contract.json`**, instead of only the pre-digested summary (`osc_profile.drowning.json`) and invented static URL presets. The raw trace exposes actual silence floors, `/vj/shock` inter-arrival bursts, `/vj/bass` duty cycle, and real build-to-drop trajectories.
- **Actual Planet slot pixels from this repo** (an existing rendered Planet frame, read-only), instead of only the text summary ("open, wide, horizon-based, colourful"). Measuring Planet's real luminance histogram, OKLCH hue/chroma spread, spatial frequency spectrum, and horizontal edge dominance gives concrete contrast targets and a real background plate for blend-mode tests.
- **Optical and photometric mechanics rather than film title name-drops.** Instead of treating *Dune*, *Blade Runner 2049*, *Prometheus*, or Ryoji Ikeda as mood words, start from measurable lighting and material physics: linear HDR with AgX/ACES Filmic tone mapping, key-to-fill stop ratios, Henyey-Greenstein forward-scattering anisotropy (`g`), Beer-Lambert height-fog extinction, Fresnel grazing reflectance, and closed-form cavity occlusion.
- **The live `three@0.187.0` WebGPU/TSL runtime on this machine's Chrome/Apple Silicon GPU**, instead of paper estimates of TSL support and frame cost.

## 3. Specific methods and tools

- **Causal OSC slice extraction (`extract_osc_slices.py` or inline setup reading `docs/port/osc/show__drowning.jsonl.gz`)**: select 4 real timestamps in the track (`idle` silence/floor, `build` sustained rise, `drop` impact + transient window, `hero` full-energy sustain) and export each with its preceding 5 s of raw `/vj/*` events into `three/scenes/colossus/concepts/osc_slices.json`. Every concept replays the slice causally through a shared signal-conditioning module (exponential attack/release followers, damped shock integrator, slow drift accumulator) up to the target timestamp.
- **Two-pass look-dev via URL flag (`?pass=beauty|value`) in `three/webgpu` + `three/tsl`**:
  - Linear HDR pipeline with `AgXToneMapping` (or `ACESFilmicToneMapping`) and controlled exposure so highlights roll off cleanly without SDR neon clipping.
  - `?pass=value` bypasses bloom and color grading and outputs raw Rec.709 luminance, proving the 3-value hierarchy and silhouette independently.
  - Concept-specific real-time methods: jittered half-res or bounded-step volumetric height fog with true shadow shafts (`Monolith Weather`); smooth-min SDF or high-density displaced sculptural form with Worley/Voronoi TSL fissures driving both cavity normals and blackbody HDR emission under high-threshold `>= 1.0` bloom (`Titan Wake`); 30k+ GPU-instanced slabs grouped into macro architectural columns with analytic cavity AO, one narrow OKLCH accent light plane, and damped ballistic fall-and-restack kinematics (`Gravity Lattice`).
- **Automated capture + runtime telemetry (`render.mjs` via `playwright-core` + `/Applications/Google Chrome.app`)**: renders all 12 `1920x1080` beauty frames plus pre-bloom value frames, fails fast on any console error, `pageerror`, or WebGPU validation error, and records `telemetry.json` (active backend WebGPU vs WebGL2, GPU adapter, pass/step counts, `renderer.info` draw calls/triangles/instances, warm-loop median ms).
- **Quantitative image, contrast, and compositor verification (`check.py` with PIL + numpy)**:
  - Per-frame photometry: luma `p1`, `p5`, `p50`, `p95`, `p99`, black-floor area (`Y < 0.03`), highlight clip area (`Y >= 0.99`).
  - Pre-bloom `240x135` downsample macro contrast (`std`, `p95 - p5`).
  - Measurable contrast vs Planet: OKLCH hue dispersion and `p95` chroma of lit pixels, 2D FFT low-vs-high spatial frequency ratio, and Sobel vertical-to-horizontal gradient ratio.
  - Inter-state visual delta (`idle` vs `build` vs `drop` vs `hero`) proving real dynamic range under actual OSC.
  - Simulated Magic mix check against a Planet frame (`additive` extra white-clip fraction, `50% crossfade`, and `luma key` background leak).
  - Contact-sheet assembly (`480 px` tiles per concept: 4 beauty states + 240 px pre-bloom value row + Planet additive/luma-key row) for the `shot-reviewer` subagent.

## 4. What, other than you or me, proves the result is right

- **Hard photometric and signal-response checks in `check.py`**, run on the 12 frames produced from real `show__drowning.jsonl.gz` slices:
  - True black floor on every frame (`p1 <= 0.01`, `p5 <= 0.03`, non-uniform `std > 0.05`).
  - Controlled lit-area and headroom budget (`idle` keeps `>= 60%` of pixels below `Y = 0.05`; `drop` achieves bright focal impact `p99 >= 0.70` while keeping clipped-white pixels `< 3%`).
  - Pre-bloom `240x135` value readability (`std >= 0.06`, `p95 - p5 >= 0.25`).
  - Measurable separation across states driven solely by real OSC slices (non-trivial frame delta from `idle` to `build` to `drop`) and measurable contrast against Planet on black floor, palette narrowness (OKLCH), lower spatial frequency, and vertical bias.
- **Simulated Magic compositor pass against Planet**: `additive(Planet, Colossus)` adds `< 5%` clipped pixels over Planet alone (no milky fog washout), and `luma_key(Colossus over Planet)` leaks `< 1%` background area above the key threshold.
- **Zero-error runtime and structural GPU telemetry (`telemetry.json`)**: zero console/page/WebGPU validation errors, explicit backend/adapter report, and concrete pass/draw/triangle/instance/step counts compatible with 1080p 60 fps on Apple Silicon.
- **Blind visual review by the `shot-reviewer` subagent**: the generated `480 px` contact sheets (beauty, pre-bloom value, and Planet mix rows) pass a frozen visual rubric judged without access to the code or rationale (colossal scale read, silhouette at 240 px, lighting craft, state escalation, and distinctness across the 3 concepts).

---

# Worker brief: three concept frames for the Colossus slot

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` and `GLOSSARY.md` first. Do not commit, do not push, do not touch git state.

## Context

- Two live VJ scenes run as three.js pages in a Tauri host that publishes Syphon. Magic Music Visuals mixes the two slots live (`crossfade`, `additive`, `luma key`, `hard cut`) and sends `/vj/*` OSC (`0..1` continuous rows, plus `/vj/shock` trigger). A scene owns no music logic: it applies only causal physical and material response (envelopes, inertia, damping, drift) to incoming `/vj/*` values.
- The Colossus slot gets a brand-new scene. The old Godot scene is rejected and is not a reference. Target craft bar: film and AAA-game cinematography, engineered to mix cleanly with the Planet slot.
- Planet is open, wide, horizon-based, and colourful. Colossus must contrast with Planet on measurable axes: deeper black floor (`p1 <= 0.01`, `p5 <= 0.03`), narrower OKLCH palette, macro forms (lower dominant spatial frequency), vertical composition and monumental scale, slow heavy camera, and hard transient impacts.
- Start from the raw sources, not only summaries:
  - Raw OSC recording: `docs/port/osc/show__drowning.jsonl.gz` (with `three/scenes/colossus/tools/osc_profile.drowning.json` only as a cross-check) and `osc/contract.json`. Real wire signals have `/vj/level`, `/vj/bass`, `/vj/beat` at ~100 Hz, `/vj/shock` firing ~0.4/s (amplitude up to 1.5 on drops), slow `/vj/intensity` and `/vj/cam_speed`, drifting `/vj/hue`, and no `build`/`breakdown`/`drop` enum on the wire.
  - Planet reference frame: locate an existing rendered Planet PNG in the repo (read-only search under `three/`, `blender/`, or `docs/`) to measure contrast axes and simulate Magic blend modes. If none exists on disk, document that fact and use a clearly labeled synthetic horizon plate built from Planet's profile.

## Task

### 1. Extract real causal OSC slices

Write a small deterministic extractor in `three/scenes/colossus/concepts/` that reads `docs/port/osc/show__drowning.jsonl.gz` and writes `three/scenes/colossus/concepts/osc_slices.json` containing 4 real moments from the track:

- `idle`: genuine quiet floor (minimal signal, autonomous motion only)
- `build`: sustained rising energy before an impact
- `drop`: hard `/vj/shock` + `/vj/bass` peak impact
- `hero`: sustained full-energy peak moment

Store each slice with its preceding 5 s of raw `/vj/*` events and its source timestamps. All 3 concepts must consume this file through a causal signal-conditioning layer (attack/release followers, slew limiters, shock decay, slow drift) stepped deterministically to the slice timestamp (plus optional `t` offset). **Do not branch visuals on state names** (`if (state === 'drop')` is forbidden): differences between the 4 frames must emerge strictly from how the scene's physical/material rig responds to the real OSC slice.

### 2. Build 3 distinct concepts as standalone three.js pages

Place each under `three/scenes/colossus/concepts/<concept>/`. Working names (keep or improve):

1. **Monolith Weather.** A colossal brutalist structure half-swallowed by directional volumetric fog, lit by one hard low key light cutting crisp shadow shafts through the haze. Optical mechanics from Greig Fraser (*Dune*), Roger Deakins (*Blade Runner 2049*), and Tarkovsky (*Stalker*). Signature technique: bounded half-res or jittered raymarched height fog with Henyey-Greenstein forward scattering and real shadow-occluded light shafts, clamped so surrounding negative space stays true black (safe for additive and luma-key mixing). Build multi-scale architectural massing (macro primary silhouette, meso stepped bays/ribs, micro grazing surface roughness) and low-angle camera optics so scale reads unmistakably as monumental, not miniature.
2. **Titan Wake.** A colossal sculptural kneeling figure or tectonic bust in an ink-black void, revealed by controlled grazing Fresnel rim light and HDR emissive fissures that breathe with bass/intensity and split open on `/vj/shock`. Optical mechanics from *Prometheus*, Ash Thorp's title work, and *Annihilation*. Signature technique: sculptural form (smooth-min SDF raymarch or high-density displaced/sculpted mesh, never stick-figure primitives) with a multi-scale TSL Worley/Voronoi crack field driving both physical cavity/normal relief and blackbody-like HDR emissive gradients, plus high-threshold bloom (`>= 1.0`) confined strictly to the emissive veins so the void stays at `Y = 0`.
3. **Gravity Lattice.** A vast architectural field of 30k+ GPU-instanced monolithic slabs seen from far below, organized into readable macro columns and negative-space canyons (avoid high-frequency grid clutter); strict monochrome with one razor-thin OKLCH accent light line/plane; on `/vj/shock` slabs fracture, fall, and re-stack in a damped spatial wave. Mechanics from Ryoji Ikeda, Tarik Barri, and *Inception*. Signature technique: 30k+ GPU-instanced slabs driven by a single TSL instance-transform kernel with analytic cavity AO and damped ballistic kinematics.

Each concept page must:
- Render in linear HDR with `AgXToneMapping` (or `ACESFilmicToneMapping`) and disciplined exposure.
- Support URL parameters `?state=idle|build|drop|hero&t=<seconds>&pass=beauty|value`, where `pass=value` skips bloom and color grading and outputs raw Rec.709 luminance to verify silhouette and 3-value hierarchy independently.
- Expose a tiny `window.__CONCEPT_TELEMETRY__` snapshot (backend `webgpu` or `webgl2`, GPU adapter/renderer info, `renderer.info` calls/triangles/geometries/textures, active instance count, shader pass and raymarch step counts, and warm-loop median frame time over 10 frames after shader compile).

### 3. Write one-page `concept.md` per concept

In each concept folder, write a tight one-page `concept.md` covering:
- **Optical and spatial mechanics**: key-to-fill stop ratio, OKLCH palette coordinates, black-floor and lit-area budget, negative space ratio, macro/meso/micro scale cues, focal length and camera grammar.
- **Live-mix behavior with Planet**: expected behavior and guardrails under Magic's `additive`, `luma key`, `crossfade`, and `hard cut`.
- **Causal OSC grammar across a song**: how `idle`, `breakdown`, `build`, and `drop` emerge from real wire signals without song-structure logic, and how multi-period drift prevents repeating within 20 s.
- **Proposed OSC rows** anchored to `osc/contract.json`: existing shared rows vs proposed scene-specific rows, each with wire range (`0..1`), transfer curve, smoothing/damping time constant, and trigger vs slow classification.
- **Signature technique and GPU budget at 1080p on Apple Silicon**: pass-by-pass breakdown backed by actual measured counts from `telemetry.json` (draw calls, triangles/instances, render targets, raymarch steps, warm-loop timing caveat).

## Rules

- **Scope and isolation**: write ONLY inside `three/scenes/colossus/`. One writer per area; never touch `three/package.json`, `osc/`, `magic/`, `blender/`, or `godot/`. Use `jq` for any JSON shell inspection, never `grep`/`sed`.
- **Ports and apps**: bind NO network ports (never touch udp 9201, 9202, 9210, 9211, 6454, 9200, 8765) and publish NO Syphon servers. Do not launch or disturb Blender, Godot, or Magic.
- **Shared GPU**: this machine is shared and loaded. Capture deterministic stills and structural GPU telemetry only; never claim an authoritative show fps.
- **Three.js and Playwright**: use three.js `0.187.0` from `three/node_modules/three` (`three/webgpu`, `three/tsl`; WebGL2 fallback allowed only if Chrome WebGPU is unavailable, and must be clearly reported). Install/use `playwright-core` from `three/scenes/colossus/package.json` driving `/Applications/Google Chrome.app`.
- **Capture script**: `three/scenes/colossus/concepts/render.mjs`. One command renders all 12 primary `1920x1080` beauty PNGs (`<concept>_<state>.png`) into `three/scenes/colossus/concepts/out/`, renders the 12 lightweight `480x270` pre-bloom grayscale `?pass=value` PNGs into `three/scenes/colossus/concepts/out/value/`, writes `three/scenes/colossus/concepts/out/telemetry.json`, and exits non-zero on any console error, uncaught page error, or WebGPU validation error.
- **Visual review discipline**: do not look at images yourself beyond checking whether a broken or blank render needs fixing. Assemble `480 px`-tile contact sheets for the `shot-reviewer` subagent so images stay out of orchestrator context.

## Acceptance test

1. `node three/scenes/colossus/concepts/render.mjs` exits `0` with zero console/page/WebGPU errors, writing:
   - 12 beauty PNGs (`1920x1080`) in `three/scenes/colossus/concepts/out/`
   - 12 pre-bloom value PNGs (`480x270`) in `three/scenes/colossus/concepts/out/value/`
   - `three/scenes/colossus/concepts/out/telemetry.json`
2. `python3 three/scenes/colossus/concepts/check.py` (stdlib or `.venv` PIL/numpy) prints a full per-frame and per-concept table and exits `0` only when all gates pass:
   - **Black floor & range**: every beauty frame is `1920x1080`, `p1 <= 0.01`, `p5 <= 0.03`, `std > 0.05`.
   - **Lit-area & headroom**: `idle` keeps `>= 60%` of pixels at `Y < 0.05`; `drop` reaches focal peak `p99 >= 0.70` with clipped-white pixels (`Y >= 0.99`) `< 3%`.
   - **Pre-bloom 240 px readability**: downsampled `240x135` value pass has `std >= 0.06` and `p95 - p5 >= 0.25`.
   - **Planet contrast & state separation**: reports OKLCH hue spread and `p95` chroma, 2D FFT macro-to-fine frequency ratio, Sobel vertical-to-horizontal gradient ratio, and inter-state L2/histogram deltas (`idle` vs `build` vs `drop` vs `hero` must be non-trivial).
   - **Simulated Magic compositor check** against the Planet frame: `additive` adds `< 5%` clipped pixels over Planet alone; `luma key` (threshold `0.04`) leaks `< 1%` background pixels.
   - **Contact sheets**: writes 3 `480 px`-tile contact sheets (`out/sheet_<concept>.png`), each showing row 1 = 4 beauty states, row 2 = 4 pre-bloom 240 px-upscaled value states, row 3 = Planet `additive` and `luma key` composites of `hero` and `drop`.
3. 3 complete one-page `concept.md` files covering every required section.
4. **Final message**: per concept, report active rendering backend and GPU adapter, created file paths, `telemetry.json` summary, and the full `check.py` table with pass/fail status.

