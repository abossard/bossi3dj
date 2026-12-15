   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:azure-devops-copilot-plugin:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agenticdeck-gh-app-extensions:agenticdeck-canvas)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:minime:minime-flow)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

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

## 1. What a top professional would do that the draft omits

- **Diagnose root causes before editing**: Trace each failure to its shader, geometry, lighting, camera, or signal cause instead of patching pixels. Separate raymarch banding, signed-noise albedo stains, excessive bloom radius, sharp 90-degree edges, and scalar-only OSC wiring.
- **Lock a Round 1 baseline and guard regressions**: Record Round 1 metrics, timings, and passing criteria before editing. Check every iteration against passing criteria so one fix never breaks another.
- **Work in isolated look-dev passes**: Validate clay massing, grayscale value hierarchy, normals and bevels, atmospheric depth falloff, and isolated bloom separately before final color. A shot must read clearly in neutral clay without bloom crutches.
- **Choreograph structural OSC response**: Inspect real channel ranges across slices first. Wire continuous transfer functions to geometry, light angle, aperture, and fog strata instead of gain sliders. Verify smooth transitions between captured slices, not only at four static timestamps.
- **Verify live-mix compositing, not solo stills**: Check frames composited over the Planet plate. Confirm that ground falloff and frame perimeters fade cleanly into true black without seams or edge clipping.
- **Enforce the GPU budget during iteration**: Treat the 5 ms live budget at `960x540` as a hard constraint per change, not a trailing check. Profile hot TSL passes (volumetric steps, noise octaves, overdraw, bloom taps) immediately when frame time rises.
- **Remove self-grading bias**: Never use the builder's own eyes as the pass bar. Keep raw images out of builder context and route visual reviews through `shot-reviewer` against the frozen rubric, as `AGENTS.md` requires.

## 2. Rawest material to start from

- **Frozen rubric and raw verdict**: `three/scenes/colossus/review/concepts-rubric.md` and `three/scenes/colossus/review/r1-verdict.json` (queried with `jq`). Read exact wording for every failed and passed criterion, plus sibling passing benchmarks.
- **Original slot brief and repo rules**: `three/scenes/colossus/briefs/concepts.md`, `AGENTS.md`, `GLOSSARY.md`, and `osc/contract.json`.
- **Raw OSC inputs and shared runtime**: `three/scenes/colossus/concepts/osc_slices.json`, `concepts/shared/signal.js`, and `concepts/shared/concept_host.js` (renderer setup, color management, tone mapping, DPR, and timing).
- **Exact gate and render code**: `concepts/check.py`, `concepts/render.mjs`, and the Planet reference plate used for live-mix checks.
- **Untouched Round 1 artifacts**: Full-resolution baseline frames (`concepts/out/<concept>_*.png`), value maps (`concepts/out/value/`), contact sheet (`concepts/out/sheet_<concept>.png`), and baseline stdout from `render.mjs` and `check.py`.
- **Concept source files**: `three/scenes/colossus/concepts/<concept>/scene.js`, `index.html`, and `concept.md` (actual TSL graphs, camera FOV and height, geometry builders, material equations, and uniform bindings).

## 3. Specific methods and tools

- **OSC trajectory audit (`jq`, `python3`)**: Tabulate every raw channel and conditioned `signal.js` output across all slices in `osc_slices.json`. Map structural controls onto channels with real dynamic separation across idle, build, drop, and hero.
- **Numbers-before-images pixel diagnostics (`.venv/bin/python`)**: Run inline read-only analysis on baseline and candidate PNGs before each visual check:
  - Perimeter and bottom-row luminance percentiles (`p95`, `p99`) to detect lifted black floors, ground bands, bottom cut-offs, and clipped bloom edges.
  - Five-zone luminance histogram (true black, deep shadow, midtone, highlight, clipped white `>= 0.98`) to verify value hierarchy and bloom restraint.
  - Luminance-normalized structural difference (edge-map IoU or normalized SSIM/L1 diff) across idle, build, and drop to prove structural change beyond brightness gain.
  - Regional edge-density distribution across screen quadrants to detect uniform crack nets and screen-space dither hatching.
  - Offline blend composite over the Planet plate using the live mix formula from `check.py` to check edge seams and figure/ground separation.
- **Isolated shader/lighting inspection (temporary toggles in `scene.js`, removed before finish)**: Switch between clay-lighting, albedo-only, normals/curvature, depth/fog falloff, and isolated bloom to verify massing, bevel glints, and roughness contrast independently.
- **Targeted three.js 0.187 WebGPU/TSL look-dev methods**:
  - Replace flat primitives with bevelled or multi-tier geometry (`ExtrudeGeometry` bevels, chamfered procedural slabs, `InstancedMesh` structural bays), analytical curvature highlights, and multi-scale world-space roughness and cavity AO.
  - Replace coarse fixed-step raymarching with IGN or blue-noise jittered stepping, or analytical depth-faded volumetric planes and cones with tight HDR bloom thresholds.
  - Establish monumental scale with ground-level low-angle cameras, vertical perspective, layered aerial-perspective fog, explicit scale cues, and calm macro dark planes framing a few primary rifts.
  - Share bevelled geometry, TSL PBR materials, and key/rim light rigs between static structures and falling debris, adding velocity-aligned tilt and spacing hierarchy.
- **Continuous GPU profiling (`node ... render.mjs <concept>`)**: Record warm-loop ms at `960x540` and `1920x1080` after each structural edit. Isolate spikes by toggling candidate TSL terms until `960x540` holds near 5 ms.
- **Blind rubric verification (`shot-reviewer` subagent)**: Send the 480 px contact sheet and value maps (at most 36 images) to `shot-reviewer` with `concepts-rubric.md` and the round number once numeric checks pass. Drive the next iteration from its JSON verdict.

## 4. Independent proof the result is right

- **Clean WebGPU run**: `node three/scenes/colossus/concepts/render.mjs <concept>` exits 0 on backend `webgpu` with zero console, page, or WebGPU validation errors.
- **All automated contract and live-mix gates**: `.venv/bin/python three/scenes/colossus/concepts/check.py <concept>` exits 0 with every original gate passing.
- **Brightness-invariant numeric checks**: Independent Python metrics on the rendered PNGs confirm true-black perimeter percentiles, restrained clipped-white area, distinct five-zone value spread, localized macro edge energy, high luminance-normalized inter-state structural difference, and clean Planet-plate composites.
- **Continuous signal integrity**: Static audit of `scene.js` confirms zero state-name or slice-name branching, and mid-slice OSC samples interpolate smoothly without visual pops.
- **Live GPU frame budget**: Warm-loop ms from `render.mjs` at `960x540` meets or approaches the 5 ms live budget with no unexplained regression versus Round 1 at either resolution.
- **Blind rubric pass**: An independent `shot-reviewer` pass (and final blind Round 2 review) against frozen `three/scenes/colossus/review/concepts-rubric.md` returns PASS on every previously failed criterion and zero regressions on Round 1 passing criteria.

---

# Worker brief: fix round for ONE Colossus concept

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker fixing `<concept>`. Read `AGENTS.md` and `GLOSSARY.md` first. Use glossary terms in names; never use the Avoid words. Do not commit, push, or touch git state. Two other workers fix the other two concepts in parallel; write only inside `three/scenes/colossus/concepts/<concept>/`.

## Goal and bar

Fix every failed criterion for `<concept>` so all 4 frames and the contact sheet pass the frozen rubric, without regressing any Round 1 passing criterion. The user picks one concept from these frames. Target the finish of a film VFX shot or high-end title sequence at live VJ frame rates (about 5 ms at `960x540`).

## Step 1: Read raw sources and lock the baseline

Read the primary artifacts directly before editing code:

1. Read `AGENTS.md`, `GLOSSARY.md`, `three/scenes/colossus/briefs/concepts.md`, `three/scenes/colossus/review/concepts-rubric.md`, and `osc/contract.json`.
2. Query `three/scenes/colossus/review/r1-verdict.json` with `jq` for your concept's full verdict (every failed and passed criterion) and sibling passing notes.
3. Read `three/scenes/colossus/concepts/shared/signal.js`, `concept_host.js`, `osc_slices.json`, `render.mjs`, and `check.py` (including Planet-plate live-mix logic and gate formulas).
4. Read your concept's `index.html`, `scene.js`, and `concept.md`.
5. Run baseline commands before any edit and record their numbers:
   - `node three/scenes/colossus/concepts/render.mjs <concept>` (record Round 1 warm-loop ms at `1920x1080` and `960x540`).
   - `.venv/bin/python three/scenes/colossus/concepts/check.py <concept>` (record baseline gate values).
6. Run read-only inline `jq` and `.venv/bin/python` baseline diagnostics (do not leave scratch scripts behind):
   - Tabulate raw OSC channels and conditioned `signal.js` outputs across all slices in `osc_slices.json` to see which signals separate idle, build, drop, and hero.
   - Measure baseline PNGs (`concepts/out/<concept>_*.png` and `concepts/out/value/`): bottom-row and perimeter luminance (`p95`, `p99`), five-zone luminance histogram (including clipped white `>= 0.98`), luminance-normalized inter-state structural difference across idle/build/drop, regional edge-density spread, and Planet-plate blend composite behavior.

## Step 2: Diagnose root causes (no band-aids)

Map each failed criterion from `r1-verdict.json` to its root cause in shader math, geometry, lighting rig, optics, or signal choreography before changing code. Keep these diagnostic scopes for your assigned concept, anchored to the raw verdict:

- `monolith_weather`: Diagnose C6 across all frames (ground plane lifting the bottom border above true black, sharp unchamfered boxes, volumetric step/dither hatching, blotchy low-frequency surface noise, excessive bloom clipping edges) and C5 (OSC wired to brightness gain instead of structural and optical shifts such as fog ceiling height, opening shafts, key-light angle, or revealed architectural massing via `signal.js`).
- `tectonic_wake`: Diagnose C4 across all frames (camera height, FOV, and crop reading as a human-scale bust instead of tens of metres with ground-level perspective, atmospheric falloff, and explicit scale cues), C7 (uniform all-over crack noise instead of calm dark macro forms broken by a few primary energy-driven rifts), and C6 on idle (blotchy dark surface stains and ragged cut-off along the bottom frame edge).
- `gravity_lattice`: Diagnose drop-frame C6 (debris using flat pale-blue shading and soft bloom blobs instead of sharing the towers' bevelled geometry, TSL PBR roughness/lighting, and readable motion/spacing hierarchy), plus the lower-left grey tile patch in hero and weaker value hierarchy in idle. Protect all passing criteria.

## Step 3: Iterate with look-dev isolation, numbers, and blind review

- **Signal purity**: Keep pure OSC-to-parameter transfer calculations separate from scene updates. Never branch on slice or state names. Confirm smooth visual progression on interpolated mid-slice OSC values.
- **Look-dev isolation**: Verify clay massing and grayscale value hierarchy without bloom first. Check bevel/normal specular response, multi-scale roughness breakup, clean atmospheric extinction into true black, and restrained HDR bloom separately. Remove any temporary debug flags before finishing.
- **Render and profile every structural change**: Run `node three/scenes/colossus/concepts/render.mjs <concept>`. Verify backend `webgpu`, zero console, page, or WebGPU errors, and warm-loop ms at `960x540` (~5 ms live target) and `1920x1080`. Profile and trim hot TSL passes immediately if frame time regresses.
- **Numbers before images**: Run `.venv/bin/python three/scenes/colossus/concepts/check.py <concept>` and repeat your inline Python pixel/structural diagnostics against the Round 1 baseline. Verify true-black perimeters, five-zone value spread, localized edge energy, luminance-normalized structural state separation, and clean Planet-plate composites before any visual review.
- **Blind visual check**: Follow `AGENTS.md`. Once numbers pass, invoke the `shot-reviewer` subagent with `three/scenes/colossus/review/concepts-rubric.md`, your rendered frames/value maps/`sheet_<concept>.png` (at most 36 images, 480 px sheet tiles), and the round number so raw images stay out of your context. Iterate on its JSON verdict until every failed criterion passes with zero regressions on Round 1 passing criteria. If `shot-reviewer` is unavailable in your runner, state that explicitly in your final message and do not claim a blind pass.

## Step 4: Finalize documentation

- Remove any temporary debug flags or scratch artifacts inside `three/scenes/colossus/concepts/<concept>/`.
- Update `three/scenes/colossus/concepts/<concept>/concept.md` where mechanics, OSC transfer grammar, or measured GPU timings changed.

## Acceptance criteria

- `node three/scenes/colossus/concepts/render.mjs <concept>` exits 0, backend `webgpu`, zero console, page, or WebGPU errors.
- `.venv/bin/python three/scenes/colossus/concepts/check.py <concept>` exits 0 with all original gates passing (no state-name branching, true black floor, live-mix gates against the Planet plate, telemetry).
- Baseline-vs-final numeric checks prove true-black perimeter discipline, restrained highlight clipping, clear five-zone value hierarchy, localized macro edge energy, luminance-normalized structural separation across states, and clean Planet-plate compositing.
- Warm-loop ms at `960x540` stays at or near the 5 ms live budget, with both `960x540` and `1920x1080` reported against baseline.
- Final `shot-reviewer` JSON verdict passes all previously failed criteria with zero regressions on Round 1 passing criteria.
- `concept.md` reflects the final implementation and timings.

## Final message

Report concisely:
- Root-cause fixes mapped to each failed criterion from `r1-verdict.json`.
- Baseline-vs-final `check.py` table and numeric pixel/structural diagnostic metrics.
- Baseline-vs-final warm-loop ms at `960x540` and `1920x1080`.
- Final `shot-reviewer` JSON verdict summary (or note if unavailable).
- Any change needed in `shared/`, `render.mjs`, or `check.py` (without editing those files).

## Rules

- Write only inside `three/scenes/colossus/concepts/<concept>/`. Never edit `concepts/shared/`, `concepts/render.mjs`, `concepts/check.py`, `concepts/osc_slices.json`, or another concept's folder.
- Never commit, push, or alter git state.
- Never bind show, debug, or test ports (`udp 9200`, `9201`, `9202`, `6454`; `tcp 8765`, `9210`, `9211`; Godot test ports `19202`, `19211`). Use only `render.mjs`'s loopback server.
- No installs, no network, no Syphon, no Blender, no Godot, and no Magic.
- Allowed shell commands: `node`, `.venv/bin/python`, `python3`, `jq`, and read-only commands. Use `jq` for JSON, never `grep` or `sed`.

