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

Run numbers first, then look at the frames yourself.

1. **Parametrized unit tests:** `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes. Cover monotonic progression across `0.0, 0.25, 0.5, 0.75, 1.0` for all four rows, frame-rate-independent `beat` attack (< 30 ms) and decay (150 to 250 ms) across 30/60/120 Hz and a `dt` spike, gamut-safe OKLCH 245 to 285 conversion, and bounded stacked high-drive outputs.
2. **Build:** `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
3. **Live Syphon conformance:** `python3 tools/gpu_lock.py run --owner scene-colossus -- python3 three/tests/kit_conformance.py --scene three/scenes/gravity_lattice` exits 0. All 20 scene rows read `effect`. `bass`, `beat`, `hue`, and `glow` each reach Syphon ratio >= 3.0. None of the other 16 rows drop more than 20% below their baseline ratio in `docs/port/kit-conformance-gravity_lattice.json`.
4. **Capture and pixel gates:** `python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs` exits 0, and `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits 0. Every gate passes, including the cam 3 glow-edge gate and the hue gate (update `check.py` inside `three/scenes/gravity_lattice/tools/` if needed so the hue gate allows 245 to 285 and enforces low-chroma stone and no full-frame white flash).
5. **Pixel telemetry (`.venv/bin/python`):** verify and report mid-fader pixel deltas (`0.0 / 0.5 / 1.0`), post-tonemap cobalt OKLCH hue range at `glow=0` and `glow=1`, stone OKLCH chroma, peak and P99 luminance on `beat`, `strobe`, and stacked high drive, and baseline vs final scene-pass GPU ms.
6. **Visual check:** look at the 480 px contact sheets of the 20 stills and the control strips yourself; confirm `beat` and `strobe` never flash full-frame white and that the stills keep the look that passed review round 3. A blind reviewer judges after you finish.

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
4. What changed across the 20 stills and contact sheets (from telemetry and your own look).
5. Contract sentence change request to the kit for `glow`, `beat`, `bass`, and `hue`.

