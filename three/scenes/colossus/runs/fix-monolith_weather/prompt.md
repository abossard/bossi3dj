# Worker brief: fix round for ONE Colossus concept

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker fixing `monolith_weather`. Read `AGENTS.md` and `GLOSSARY.md` first. Use glossary terms in names; never use the Avoid words. Do not commit, push, or touch git state. Two other workers fix the other two concepts in parallel; write only inside `three/scenes/colossus/concepts/monolith_weather/`.

## Goal and bar

Fix every failed criterion for `monolith_weather` so all 4 frames and the contact sheet pass the frozen rubric, without regressing any Round 1 passing criterion. The user picks one concept from these frames. Target the finish of a film VFX shot or high-end title sequence at live VJ frame rates (about 5 ms at an internal resolution of 0.5 to 0.75 of 1080p).

## Step 1: Read raw sources and lock the baseline

Read the primary artifacts directly before editing code:

1. Read `AGENTS.md`, `GLOSSARY.md`, `three/scenes/colossus/briefs/concepts.md`, `three/scenes/colossus/review/concepts-rubric.md`, and `osc/contract.json`.
2. Query `three/scenes/colossus/review/r1-verdict.json` with `jq` for your concept's full verdict (every failed and passed criterion) and sibling passing notes.
3. Read `three/scenes/colossus/concepts/shared/signal.js`, `concept_host.js`, `osc_slices.json`, `render.mjs`, and `check.py` (including Planet-plate live-mix logic and gate formulas).
4. Read your concept's `index.html`, `scene.js`, and `concept.md`.
5. Run baseline commands before any edit and record their numbers:
   - `node three/scenes/colossus/concepts/render.mjs monolith_weather` (record Round 1 warm-loop ms at the sizes `render.mjs` reports, `1920x1080` and the value-pass size).
   - `.venv/bin/python three/scenes/colossus/concepts/check.py monolith_weather` (record baseline gate values).
6. Run read-only inline `jq` and `.venv/bin/python` baseline diagnostics (do not leave scratch scripts behind):
   - Tabulate raw OSC channels and conditioned `signal.js` outputs across all slices in `osc_slices.json` to see which signals separate idle, build, drop, and hero.
   - Measure baseline PNGs (`concepts/out/monolith_weather_*.png` and `concepts/out/value/`): bottom-row and perimeter luminance (`p95`, `p99`), five-zone luminance histogram (including clipped white `>= 0.98`), luminance-normalized inter-state structural difference across idle/build/drop, regional edge-density spread, and Planet-plate blend composite behavior.

## Step 2: Diagnose root causes (no band-aids)

Map each failed criterion from `r1-verdict.json` to its root cause in shader math, geometry, lighting rig, optics, or signal choreography before changing code. Keep these diagnostic scopes for your assigned concept, anchored to the raw verdict:

- `monolith_weather`: Diagnose C6 across all frames (ground plane lifting the bottom border above true black, sharp unchamfered boxes, volumetric step/dither hatching, blotchy low-frequency surface noise, excessive bloom clipping edges) and C5 (OSC wired to brightness gain instead of structural and optical shifts such as fog ceiling height, opening shafts, key-light angle, or revealed architectural massing via `signal.js`).
- `tectonic_wake`: Diagnose C4 across all frames (camera height, FOV, and crop reading as a human-scale bust instead of tens of metres with ground-level perspective, atmospheric falloff, and explicit scale cues), C7 (uniform all-over crack noise instead of calm dark macro forms broken by a few primary energy-driven rifts), and C6 on idle (blotchy dark surface stains and ragged cut-off along the bottom frame edge).
- `gravity_lattice`: Diagnose drop-frame C6 (debris using flat pale-blue shading and soft bloom blobs instead of sharing the towers' bevelled geometry, TSL PBR roughness/lighting, and readable motion/spacing hierarchy), plus the lower-left grey tile patch in hero and weaker value hierarchy in idle. Protect all passing criteria.

## Step 3: Iterate with look-dev isolation, numbers, and blind review

- **Signal purity**: Keep pure OSC-to-parameter transfer calculations separate from scene updates. Never branch on slice or state names. Confirm smooth visual progression on interpolated mid-slice OSC values.
- **Look-dev isolation**: Verify clay massing and grayscale value hierarchy without bloom first. Check bevel/normal specular response, multi-scale roughness breakup, clean atmospheric extinction into true black, and restrained HDR bloom separately. Remove any temporary debug flags before finishing.
- **Render and profile every structural change**: Run `node three/scenes/colossus/concepts/render.mjs monolith_weather`. Verify backend `webgpu`, zero console, page, or WebGPU errors, and warm-loop ms at the sizes `render.mjs` reports (live target: about 5 ms at an internal resolution of 0.5 to 0.75 of 1080p). Profile and trim hot TSL passes immediately if frame time regresses.
- **Numbers before images**: Run `.venv/bin/python three/scenes/colossus/concepts/check.py monolith_weather` and repeat your inline Python pixel/structural diagnostics against the Round 1 baseline. Verify true-black perimeters, five-zone value spread, localized edge energy, luminance-normalized structural state separation, and clean Planet-plate composites before any visual review.
- **Look yourself**: view your own frames, value maps and sheet, and iterate until you judge every previously failed criterion passes and nothing that passed regressed. A blind `shot-reviewer` round runs after you finish, outside your run, with the same frozen rubric.

## Step 4: Finalize documentation

- Remove any temporary debug flags or scratch artifacts inside `three/scenes/colossus/concepts/monolith_weather/`.
- Update `three/scenes/colossus/concepts/monolith_weather/concept.md` where mechanics, OSC transfer grammar, or measured GPU timings changed.

## Acceptance criteria

- `node three/scenes/colossus/concepts/render.mjs monolith_weather` exits 0, backend `webgpu`, zero console, page, or WebGPU errors.
- `.venv/bin/python three/scenes/colossus/concepts/check.py monolith_weather` exits 0 with all original gates passing (no state-name branching, true black floor, live-mix gates against the Planet plate, telemetry).
- Baseline-vs-final numeric checks prove true-black perimeter discipline, restrained highlight clipping, clear five-zone value hierarchy, localized macro edge energy, luminance-normalized structural separation across states, and clean Planet-plate compositing.
- Warm-loop ms reported against baseline at the sizes `render.mjs` measures; other workers render at the same time on a loaded machine, so the numbers are indicative.
- Your own look check says every previously failed criterion passes with zero regressions.
- `concept.md` reflects the final implementation and timings.

## Final message

Report concisely:
- Root-cause fixes mapped to each failed criterion from `r1-verdict.json`.
- Baseline-vs-final `check.py` table and numeric pixel/structural diagnostic metrics.
- Baseline-vs-final warm-loop ms at the sizes `render.mjs` measures.
- Your own verdict per criterion and frame, one line each.
- Any change needed in `shared/`, `render.mjs`, or `check.py` (without editing those files).

## Rules

- Write only inside `three/scenes/colossus/concepts/monolith_weather/`. Never edit `concepts/shared/`, `concepts/render.mjs`, `concepts/check.py`, `concepts/osc_slices.json`, or another concept's folder.
- Never commit, push, or alter git state.
- Never bind show, debug, or test ports (`udp 9200`, `9201`, `9202`, `6454`; `tcp 8765`, `9210`, `9211`; Godot test ports `19202`, `19211`). Use only `render.mjs`'s loopback server.
- No windows until 15:00 CET on 2026-12-02 (the user is presenting): only the headless renderer (`render.mjs` runs Chrome `--headless=new`); no `open`, no visible browser, no app windows, no Syphon viewers.
- No installs, no network, no Syphon, no Blender, no Godot, and no Magic.
- Allowed shell commands: `node`, `.venv/bin/python`, `python3`, `jq`, and read-only commands. Use `jq` for JSON, never `grep` or `sed`.

