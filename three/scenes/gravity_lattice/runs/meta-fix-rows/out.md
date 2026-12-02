   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:azure-devops-copilot-plugin:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agenticdeck-gh-app-extensions:agenticdeck-canvas)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-flow)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-wiki)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

## 1. What a top professional would do here

- **Diagnose signal loss before raising gains.** Trace each weak control from OSC wire to Syphon pixels. Separate four failure modes: change buried under idle motion, highlight clipping on the tone-mapper shoulder, sparse screen coverage or sub-pixel motion, and envelope decay before the sweep samples a frame.
- **Tune mid-fader playability, not only 0-to-1 endpoints.** Conformance sweeps test endpoints. A VJ plays 0.25, 0.5, and 0.75. Shape perceptual response curves so each quarter of the fader produces clear motion or light without early clipping or a bottom dead zone.
- **Verify post-tonemap OKLCH pixels, not only linear shader inputs.** Tone mappers such as ACES Filmic shift bright cobalt toward violet and drop chroma at high luminance. Measure OKLCH hue and stone chroma on final rendered sRGB pixels at both `glow=0` and `glow=1`.
- **Check stacked live-show states for headroom.** Magic drives `glow`, `beat`, and `bass` high together during drops, and `strobe` can fire on top. Test combined high states so additive light never flashes full-frame white, pushes cobalt past OKLCH 285, or fails the cam 3 glow-edge gate.
- **Enforce frame-rate-independent envelopes aligned to real input timing.** Integrate `beat` attack (< 30 ms) and decay (150 to 250 ms) from clamped `dt`, never per-frame factors. Verify how `beat` behaves under both short pulses and held sweep steps without adding beat detection.
- **Keep GPU cost and draw calls flat.** Measure baseline scene-pass GPU ms before editing. Implement bounce light, slab shudder, and travelling seam pulses inside existing shaders and uniforms instead of adding dynamic lights or CPU mesh rebuilds.

## 2. Rawest material to start from

- `docs/port/kit-conformance-gravity_lattice.json` (read with `jq`): exact idle noise floor, per-row pixel deltas, host-check ratios, and Syphon-sweep ratios instead of the summary numbers.
- `three/tests/kit_conformance.py`: exact OSC sweep sequence, hold duration, settle delay, frame-sampling window, and ratio formula.
- `osc/contract.json` (read with `jq`), `osc/CONTROLS.md`, and relevant generator bindings in `magic/`: exact wire ranges and signal waveforms that Magic sends on `glow`, `beat`, `bass`, `hue`, and `strobe`.
- Raw scene source in `three/scenes/gravity_lattice/` and `three/kit/API.md`: control core, uniform bindings, datum seam and strand shaders, slab transforms, beam dust, lighting rig, tone-mapping setup, and camera presets.
- `three/scenes/gravity_lattice/tools/capture.mjs` and `three/scenes/gravity_lattice/tools/check.py`: exact capture states, GPU timestamp query, cam 3 glow-edge gate math, and hue-gate math.
- Baseline capture output before edits: current idle variance, per-control pixel deltas, post-tonemap OKLCH values, and scene-pass GPU ms.

## 3. Specific methods and tools

- **JSON inspection with `jq`:** extract baseline ratios, idle floors, and contract rows from `docs/port/kit-conformance-gravity_lattice.json` and `osc/contract.json`.
- **End-to-end attenuation table:** trace `glow`, `beat`, `bass`, and `hue` across wire input -> control core -> uniform/geometry delta -> rendered pixel delta vs idle floor -> root bottleneck.
- **Budget-preserving shader shaping:**
  - `glow`: analytic datum-plane distance and normal bounce terms on walls and bevels, plus calibrated emissive and strand-thickness scaling.
  - `beat`: clamped-`dt` attack/decay envelope driving a spatial wave along the datum axis and bounded slab-edge flashes.
  - `bass`: phase-staggered vertical vertex or instance displacement on slabs (strongest near the seam), upward beam-dust lift, and seam widening.
  - `hue`: gamut-safe OKLCH (245 to 285) to linear sRGB conversion with tone-map drift compensation, cold-steel to warm-sodium-grey key-light shift, and low-chroma stone protection.
- **Parametrized unit tests (`node --test`):** test monotonic curves at `0.0, 0.25, 0.5, 0.75, 1.0`, `dt` invariance across 30, 60, and 120 Hz plus a large `dt` spike, gamut-safe OKLCH bounds, and bounded stacked-high outputs (`glow=1, beat=1, bass=1`).
- **Serialized GPU runs via `tools/gpu_lock.py`:** run `kit_conformance.py` on the shared `three-host` (`python3 tools/three_host.py`) and `capture.mjs` on the shared headless Chrome, one GPU job at a time.
- **Numbers-first pixel analysis (`.venv/bin/python`):** run `check.py` and compute mid-fader pixel deltas (`0.0 / 0.5 / 1.0`), post-tonemap cobalt OKLCH hue at `glow=0` and `glow=1`, stone OKLCH chroma, peak/P99 luminance under `beat`/`strobe`/stacked high drive, and baseline vs final scene-pass GPU ms.
- **Isolated visual judging (`shot-reviewer`):** send 480 px contact sheets of the 20 stills and control strips (at most 36 images per call) with a frozen rubric to the `shot-reviewer` subagent so raw images stay out of worker context.

## 4. What proves the result is right

- **Live Syphon conformance (`three/tests/kit_conformance.py` on the shared `three-host`):** proves from live Syphon pixels that all 20 rows read `effect`, `bass`, `beat`, `hue`, and `glow` reach Syphon ratio >= 3.0, and no other row drops more than 20% below its baseline ratio.
- **Deterministic pixel gates (`capture.mjs` + `check.py`):** proves on rendered WebGPU frames that every gate passes, including cam 3 glow-edge, post-tonemap OKLCH 245 to 285 hue, low-chroma stone, and no full-frame white flash on `beat`, `strobe`, or stacked high drive.
- **Rendered pixel telemetry:** monotonic pixel deltas across `0.0 / 0.5 / 1.0` for all four controls, cobalt pixels inside OKLCH 245 to 285 at both `glow=0` and `glow=1`, and scene-pass GPU ms at or near baseline.
- **Parametrized tests (`node --test`) and clean bundle (`three/kit/build.mjs`):** prove frame-rate-independent attack/decay math, monotonic curves, gamut-safe color math, and clean build output.
- **`shot-reviewer` JSON verdict:** an independent visual judge confirms on 480 px contact sheets against a frozen rubric that each control reads clearly across cameras and that `beat` and `strobe` never flash full-frame white.

---

# Worker brief: Gravity Lattice, four weak control rows

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Do not commit, push, or touch git state.

## Read first (raw material before edits)

1. Repo rules and terms: `AGENTS.md`, `GLOSSARY.md`, `three/kit/API.md`, `three/scenes/gravity_lattice/README.md`.
2. Conformance raw data and harness: inspect `docs/port/kit-conformance-gravity_lattice.json` with `jq` (idle noise floor, per-row Syphon and host ratios) and read `three/tests/kit_conformance.py` (exact sweep values, hold durations, frame-sampling timing, and ratio math).
3. Contract and Magic waveforms: inspect `osc/contract.json` with `jq`, read `osc/CONTROLS.md`, and check relevant bindings in `magic/` to see the exact waveforms Magic sends on `glow`, `beat`, `bass`, `hue`, and `strobe`.
4. Scene and gate code: read all source files under `three/scenes/gravity_lattice/`, including `tools/capture.mjs` and `tools/check.py`.

## Defect

In `docs/port/kit-conformance-gravity_lattice.json` (`syphon_sweep.rows`), 16 of 20 scene rows read `effect` (ratio 2.2 to 50). Four rows read `no_effect`: `bass` 1.43, `beat` 1.40, `hue` 1.12, `glow` 1.77 (host-check ratios 1.14, 1.68, 2.05, 1.18). Done means every row moves live Syphon pixels measurably and visibly across its range as a playable VJ instrument.

## Method

### 1. Baseline and root-cause attribution (before editing code)

- Record baseline scene-pass GPU ms and draw calls from `capture.mjs` (under `gpu_lock.py`) or existing baseline output.
- Trace `glow`, `beat`, `bass`, and `hue` end-to-end: wire 0..1 -> control core -> uniform/material/geometry delta -> tone mapping and bloom -> Syphon frame sample.
- Record a 4-row attenuation table identifying why each row scored near 1.0 (idle noise floor, tone-mapper shoulder or blue-to-violet hue skew, sparse screen coverage, sub-pixel displacement, or sweep hold time vs envelope decay).

### 2. Target screen behavior and engineering constraints

Document the screen behavior of each row in `three/scenes/gravity_lattice/README.md` and include requested contract sentence updates in your final message.

- `glow` (Datum Glow; Magic sends beat plus loudness above average): brighten the datum plane and every surface it lights, and thicken the strands. At 0, leave a faint seam. At 1, produce a blazing seam with strong cobalt bounce on the walls.
- `beat`: send a fast pulse along the datum plane and flash lit slab edges on each beat (attack < 30 ms, decay 150 to 250 ms). Never flash full-frame white. Ensure the envelope responds cleanly to both short pulses and conformance sweep steps without adding beat detection.
- `bass`: show low-frequency weight. Shudder the towers' slabs with small, fast vertical offsets (largest near the seam, damped away from it), lift dust in the beam, and thicken the seam.
- `hue`: rotate cobalt only inside OKLCH hue 245 to 285 (Planet keeps 230 to 290 clear) and shift the key light from cold steel to warm sodium-grey. Keep stone low-chroma across all hue and glow states.

Engineering requirements:

- Keep all music logic in Magic. The scene shapes response (attack, decay, curve) and never detects beats.
- Shape mid-fader curves so `0.0, 0.25, 0.5, 0.75, 1.0` each show distinct, usable progression with no early clip or bottom dead zone.
- Integrate `beat` attack/decay and `bass` motion from clamped `dt` so timing is identical at 30, 60, and 120 Hz.
- Verify OKLCH hue (245 to 285) and low stone chroma on post-tonemap sRGB pixels at both `glow=0` and `glow=1`, compensating for tone-mapper hue drift.
- Preserve headroom under stacked high drive (`glow=1, beat=1, bass=1`, across `hue=0` and `hue=1`, and with `strobe`): never clip to full-frame white or break the cam 3 glow-edge gate.
- Drive wall bounce, slab shudder, and travelling seam pulses inside existing shaders, instanced attributes, and uniforms so scene-pass GPU ms and draw calls stay at or near baseline.

## Acceptance tests

Run numbers first, then visual review via `shot-reviewer`.

1. **Parametrized unit tests:** `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes. Cover monotonic progression across `0.0, 0.25, 0.5, 0.75, 1.0` for all four rows, frame-rate-independent `beat` attack (< 30 ms) and decay (150 to 250 ms) across 30/60/120 Hz and a `dt` spike, gamut-safe OKLCH 245 to 285 conversion, and bounded stacked high-drive outputs.
2. **Build:** `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
3. **Live Syphon conformance:** `python3 tools/gpu_lock.py run --owner scene-colossus -- python3 three/tests/kit_conformance.py --scene three/scenes/gravity_lattice` exits 0. All 20 scene rows read `effect`. `bass`, `beat`, `hue`, and `glow` each reach Syphon ratio >= 3.0. None of the other 16 rows drop more than 20% below their baseline ratio in `docs/port/kit-conformance-gravity_lattice.json`.
4. **Capture and pixel gates:** `python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs` exits 0, and `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits 0. Every gate passes, including the cam 3 glow-edge gate and the hue gate (update `check.py` inside `three/scenes/gravity_lattice/tools/` if needed so the hue gate allows 245 to 285 and enforces low-chroma stone and no full-frame white flash).
5. **Pixel telemetry (`.venv/bin/python`):** verify and report mid-fader pixel deltas (`0.0 / 0.5 / 1.0`), post-tonemap cobalt OKLCH hue range at `glow=0` and `glow=1`, stone OKLCH chroma, peak and P99 luminance on `beat`, `strobe`, and stacked high drive, and baseline vs final scene-pass GPU ms.
6. **Visual review (`shot-reviewer`):** per `AGENTS.md`, send 480 px tile contact sheets of the 20 stills and control strips (at most 36 images per call) with a frozen rubric to the `shot-reviewer` subagent. Keep raw images out of your own context. Confirm `beat` and `strobe` never flash full-frame white and summarize what changed from pixel telemetry and the `shot-reviewer` JSON verdicts.

## Rules

- **Write scope (one writer per area):** write only under `three/scenes/gravity_lattice/`. Never modify `concepts/`, `review/`, `out-r2/`, `three/kit/`, `osc/`, or `magic/`. Put contract sentence changes in your final message as a request to the kit.
- **No git:** do not commit, push, or run git write commands.
- **Shared GPU lock:** run every GPU-heavy command (vork render, WebGPU capture in the shared Chrome, three-host conformance or benchmark, Magic test) as `python3 tools/gpu_lock.py run --owner scene-colossus -- <command>`, one at a time on the machine.
- **Shared processes and focus:** use only the one shared headless Chrome and the one shared `three-host` (`python3 tools/three_host.py`; never launch your own). No window may take focus; never run `open`.
- **Forbidden apps, ports, and Syphon names:** no Blender, no Godot, no Magic. Never bind show ports (`udp 9201`, `udp 9202`, `udp 6454`, `9210`, `9211`, `udp 9200`, `8765`) or publish show Syphon names (`CAM_OUT - Blender`, `COLOSSUS_OUT`).
- **Environment and tools:** no package installs and no network access. Use only `node`, `.venv/bin/python`, `python3`, `jq` (never `grep` or `sed` on JSON), and read-only shell commands. Follow `GLOSSARY.md` terms and never use its _Avoid_ words.

## Final report

Return concise bullets with:

1. The 4-row root-cause attenuation table.
2. Before/after Syphon and host ratios for `bass`, `beat`, `hue`, and `glow`, plus the largest percentage drop among the other 16 rows.
3. Pixel telemetry: `0.0 / 0.5 / 1.0` deltas, post-tonemap cobalt OKLCH hue (`glow=0` and `glow=1`), stone chroma, peak/P99 luma (`beat`, `strobe`, stacked high), and baseline vs final scene-pass GPU ms.
4. What changed across the 20 stills and contact sheets (from telemetry and `shot-reviewer` JSON verdicts).
5. Contract sentence change request to the kit for `glow`, `beat`, `bass`, and `hue`.

