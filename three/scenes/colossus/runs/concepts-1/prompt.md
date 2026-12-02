# Worker brief: three concept frames for the Colossus slot

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` and `GLOSSARY.md` first. Do not commit, do not push, do not touch git state.

## Context

- Two live VJ scenes run as three.js pages in a Tauri host that publishes Syphon. Magic Music Visuals mixes the two slots live (`crossfade`, `additive`, `luma key`, `hard cut`) and sends `/vj/*` OSC (`0..1` continuous rows, plus `/vj/shock` trigger). A scene owns no music logic: it applies only causal physical and material response (envelopes, inertia, damping, drift) to incoming `/vj/*` values.
- The Colossus slot gets a brand-new scene. The old Godot scene is rejected and is not a reference. Target craft bar: film and AAA-game cinematography, engineered to mix cleanly with the Planet slot.
- Planet is open, wide, horizon-based, and colourful. Colossus must contrast with Planet on measurable axes: deeper black floor (`p1 <= 0.01`, `p5 <= 0.03`), narrower OKLCH palette, macro forms (lower dominant spatial frequency), vertical composition and monumental scale, slow heavy camera, and hard transient impacts.
- Start from the raw sources, not only summaries:
  - Raw OSC recording: `docs/port/osc/show__drowning.jsonl.gz` (with `three/scenes/colossus/tools/osc_profile.drowning.json` only as a cross-check) and `osc/contract.json`. Real wire signals have `/vj/level`, `/vj/bass`, `/vj/beat` at ~100 Hz, `/vj/shock` firing ~0.4/s (amplitude up to 1.5 on drops), slow `/vj/intensity` and `/vj/cam_speed`, drifting `/vj/hue`, and no `build`/`breakdown`/`drop` enum on the wire.
  - Planet slot: its session is building three concepts right now (`three/scenes/planet/briefs/concepts-draft.md`, read-only): `horizon` (black hole with a lensed white-hot accretion disk), `aurora` (green and magenta aurora curtains over black ice), `swarm` (a planet of a million glowing particles). So Planet is space and sky, curved, fine-detailed, cool or white-hot; it expects this slot to be monumental, hazy and earthbound. Keep Colossus palettes away from aurora green and magenta and from the disk's white-hot orange-white; favour hard rectilinear or sculpted mass over particles and rings.
  - Planet plate for blend tests: use any `three/scenes/planet/concepts/*/shots/*.png` present when you run `check.py` (read-only); if none exist yet, use a clearly labelled synthetic plate (bright wide horizon, colourful sky, black space above) and say so. The old Blender planet is not a reference.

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
- **Three.js and capture, no installs**: use three.js `0.187.0` from `three/node_modules/three` (`three/webgpu`, `three/tsl`, via an import map; WebGL2 fallback allowed only if Chrome WebGPU is unavailable, and must be clearly reported). No npm installs, no network. Drive headless `/Applications/Google Chrome.app` directly over the DevTools protocol, serving `three/` from a loopback HTTP server on a random free port, like `three/scenes/planet/tools/capture.mjs` (read it, write your own copy in your folder; do not import from the Planet folder). Same page contract as Planet: the page sets `window.__vjReady = true` after the capture frame and `window.__vjInfo = { backend, msPerFrame, ... }` with the telemetry below.
- **Python**: `.venv/bin/python` (has PIL and numpy); stdlib-only scripts may use `python3`.
- **Capture script**: `three/scenes/colossus/concepts/render.mjs`. One command renders all 12 primary `1920x1080` beauty PNGs (`<concept>_<state>.png`) into `three/scenes/colossus/concepts/out/`, renders the 12 lightweight `480x270` pre-bloom grayscale `?pass=value` PNGs into `three/scenes/colossus/concepts/out/value/`, writes `three/scenes/colossus/concepts/out/telemetry.json`, and exits non-zero on any console error, uncaught page error, or WebGPU validation error.
- **Iterate on the look**: view your own PNGs and iterate until each frame would hold up as a still from a high-end title sequence or film VFX shot, not a shader demo; numbers passing is not enough. Assemble `480 px`-tile contact sheets; a separate reviewer judges them after you finish.
- **Allowed shell**: `node`, `.venv/bin/python`, `python3`, `jq`, and read-only commands. No git commands, no `npm install`, no `make` targets that open apps.

## Acceptance test

1. `node three/scenes/colossus/concepts/render.mjs` exits `0` with zero console/page/WebGPU errors, writing:
   - 12 beauty PNGs (`1920x1080`) in `three/scenes/colossus/concepts/out/`
   - 12 pre-bloom value PNGs (`480x270`) in `three/scenes/colossus/concepts/out/value/`
   - `three/scenes/colossus/concepts/out/telemetry.json`
2. `.venv/bin/python three/scenes/colossus/concepts/check.py` prints a full per-frame and per-concept table and exits `0` only when all gates pass:
   - **Black floor & range**: every beauty frame is `1920x1080`, `p1 <= 0.01`, `p5 <= 0.03`, `std > 0.05`.
   - **Lit-area & headroom**: `idle` keeps `>= 60%` of pixels at `Y < 0.05`; `drop` reaches focal peak `p99 >= 0.70` with clipped-white pixels (`Y >= 0.99`) `< 3%`.
   - **Pre-bloom 240 px readability**: downsampled `240x135` value pass has `std >= 0.06` and `p95 - p5 >= 0.25`.
   - **Planet contrast & state separation**: reports OKLCH hue spread and `p95` chroma, 2D FFT macro-to-fine frequency ratio, Sobel vertical-to-horizontal gradient ratio, and inter-state L2/histogram deltas (`idle` vs `build` vs `drop` vs `hero` must be non-trivial).
   - **Simulated Magic compositor check** against the Planet frame: `additive` adds `< 5%` clipped pixels over Planet alone; `luma key` (threshold `0.04`) leaks `< 1%` background pixels.
   - **Contact sheets**: writes 3 `480 px`-tile contact sheets (`out/sheet_<concept>.png`), each showing row 1 = 4 beauty states, row 2 = 4 pre-bloom 240 px-upscaled value states, row 3 = Planet `additive` and `luma key` composites of `hero` and `drop`.
3. 3 complete one-page `concept.md` files covering every required section.
4. **Final message**: per concept, report active rendering backend and GPU adapter, created file paths, `telemetry.json` summary, and the full `check.py` table with pass/fail status.

