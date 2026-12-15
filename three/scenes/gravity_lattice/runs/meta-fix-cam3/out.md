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
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

## 1. What a top professional would do that the draft does not ask for

- **Isolate the failing pipeline stage before editing datum masks.** A hard or jagged lower edge can come from depth-buffer intersection against slabs, bloom threshold or kernel truncation, camera far-plane clipping, or oblique UV compression (`fwidth` collapse).
- **Account for bloom gain and the `12.92x` sRGB dark-end slope.** A small linear value such as `0.005` at a quad border turns into a sharp visible step after bloom and sRGB encoding. The envelope needs compact support with `C1` continuity (`f = 0` and `f' = 0`) strictly inside the quad boundary.
- **Test `drop_cam3` and `drop4_cam3` with debris hidden.** Passing while debris hides the beam does not prove the defect is absent. High-energy drop states can worsen the clip and expose it between moving debris.
- **Measure cobalt excess, not only Rec. 709 luma, in `check.py`.** Blue contributes only `7.2%` to Rec. 709 luma (`0.0722 * B`). A harsh cobalt step looks small in luma yet glares in blue excess (`B - max(R, G)`). A naive adjacent-pixel check also trips on slab silhouettes and misses 2-to-4-pixel blurred box cliffs.
- **Calibrate the new gate red-green on the failing round-2 frames first.** Prove the gate fails on the broken renders before editing shaders.
- **Diagnose why cam 3 slabs look flat before adding noise.** Flat grey top faces often stem from uniform `N dot L`, horizon-only lights that hide roughness, missing top-face projection, or detail that blurs out at cam 3's 1080p pixel footprint.
- **Quantify non-regression on the other 15 frames and GPU timing.** Compare pixel metrics and scene pass GPU ms against the pre-edit baseline instead of relying on memory.

## 2. Rawest material to start from

- **Baseline PNG pixel arrays in `three/scenes/gravity_lattice/out/beauty/`.** Read all 5 cam 3 stills and all 15 other stills as numeric RGB arrays before overwriting them. Sample 1D scanlines across the glow cliff and slab faces.
- **Unedited review files.** Read `three/scenes/gravity_lattice/review/production-rubric.md` in full and query `three/scenes/gravity_lattice/review/production-r2-verdict.json` with `jq` for exact C6 wording and frame notes.
- **Full rendering pipeline source.** Read `geometry.js`, `shaders.js`, camera transforms and near/far planes, lighting and IBL setup, music-state presets, and the bloom and tone-mapping pass (inspect `three/kit/` read-only if shared there).
- **Isolated WebGPU diagnostic captures.** Capture cam 3 with each datum role soloed (`0`, `0.5`, `1`), `depthTest` toggled, bloom bypassed, debris hidden on drop states, and false-color highlights of near-zero linear radiance (`0.0005` to `0.02`).

## 3. Specific methods and tools

- **JSON extraction with `jq`.** Pull all C6 findings and cam 3 notes from `review/production-r2-verdict.json` without `grep` or `sed`.
- **Pixel forensics with `.venv/bin/python`.** Compute vertical and horizontal profiles in RGB, Rec. 709 luma, and cobalt excess (`B - max(R, G)`). Locate exact edge pixel rows. Measure `build_cam3.png` slab pixel size, within-face contrast, and inter-slab variance. Record baseline stats for all 15 non-cam-3 frames.
- **Single-variable pipeline ablation under `tools/gpu_lock.py`.** Toggle one datum role, depth test, bloom pass, or debris layer at a time to identify the exact source of the block and jagged edge. Inspect `fwidth` screen-space fade rates on cam 3.
- **Analytic falloff and depth-safe shading.** Enforce `C1` compactly supported falloff inside quad borders so post-bloom sRGB glow drops below `1/255` before the mesh edge. Replace any hard depth cut with soft depth fade, non-intersecting clearance, or analytic beam-distance evaluation.
- **Footprint-matched slab breakup.** Size macro, meso, and micro strata, wear, per-slab seed variation, roughness, and subtle normal breakup to the measured 1080p cam 3 slab pixel span using `fwidth`-clamped frequencies. Scope via top-face facingness (`abs(N.y)`) so low-angle cameras stay unchanged.
- **Red-green verification suite.** Verify the new `check.py` gate fails on round-2 cam 3 frames, then passes after the fix. Run `node --test`, `build.mjs`, locked `capture.mjs`, `check.py`, 15-frame baseline diffs, and full visual review of all 20 frames.

## 4. What, other than you or me, proves the result is right

- **Red-green `check.py` gate evidence.** The gate fails on the original round-2 `idle_cam3`, `build_cam3`, and `breakdown_cam3` frames at the hard glow edge, then passes on all 5 new cam 3 frames.
- **Unoccluded drop-state proof.** `drop_cam3` and `drop4_cam3` pass the glow-edge check even with debris temporarily hidden.
- **Quantitative slab and regression metrics.** Cam 3 slab faces show measurable multi-scale contrast and inter-slab variance gains above 2 px scale without 1 px aliasing. The 15 non-cam-3 frames match baseline metrics within tight tolerance.
- **Clean tests, build, WebGPU capture, and GPU budget.** `node --test`, `build.mjs`, locked `capture.mjs` (WebGPU, zero errors), and `check.py` all exit `0`, with scene pass GPU ms within baseline budget.
- **Next blind review round.** The blind `shot-reviewer` passes C6 on all 5 cam 3 stills against the frozen `review/production-rubric.md` while keeping 20/20 stills and all contact sheets passing.

---

# Worker brief: Gravity Lattice, cam 3 beam glow and slab breakup fix

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` first. Do not commit, push, stage, or touch git state.

## Defect

Round 2 blind review (`three/scenes/gravity_lattice/review/production-r2-verdict.json`, rubric `three/scenes/gravity_lattice/review/production-rubric.md`) passes 17 of 20 stills and all sheets. It fails C6 on three cam 3 frames (`out/beauty/idle_cam3.png`, `build_cam3.png`, `breakdown_cam3.png`): the cobalt beam glow sits in a hard-edged rectangular block with a hard or jagged lower edge, like clipped bloom or a card. `drop_cam3` and `drop4_cam3` pass while debris covers that region. In `build_cam3`, slab faces also read as flat grey squares.

## Step 1: Inspect raw material before editing

Do not start from summaries or assume datum UV masks are the sole cause. Before changing code or overwriting `out/beauty/`:

1. Read `three/scenes/gravity_lattice/review/production-rubric.md` in full. Query `three/scenes/gravity_lattice/review/production-r2-verdict.json` with `jq` for every cam 3 and C6 finding.
2. Inspect the existing round-2 PNGs in `three/scenes/gravity_lattice/out/beauty/` as raw numeric RGB arrays with `.venv/bin/python`.
   - Extract 1D vertical and horizontal scanlines across the cam 3 glow block in RGB, Rec. 709 luma, and cobalt excess (`B - max(R, G)`). Record the exact pixel coordinates of the hard or jagged lower edge.
   - Measure `build_cam3.png` slab face pixel dimensions, within-face contrast, and inter-slab variance.
   - Record baseline numeric stats for all 15 non-cam-3 frames (and keep any temporary baseline copy only inside `three/scenes/gravity_lattice/`, then delete it before finishing).
3. Read the complete rendering path: `geometry.js` (datum and slab bounds, UVs, normals, instances), `shaders.js` (datum blending, depth state, slab BRDF), camera near/far planes and transforms, lights and IBL, music-state presets, and the bloom and tone-mapping pipeline (inspect `three/kit/` read-only if shared there).

## Step 2: Isolate the exact root cause

Run single-variable diagnostic ablations on cam 3 under `tools/gpu_lock.py` to prove which stage creates the block and jagged lower edge:

- Solo each datum sheet (`role 0`, `role 0.5`, `role 1`).
- Toggle `depthTest` to test whether slab or abyss geometry cuts the jagged lower edge.
- Check camera far-plane clipping and oblique screen-space fade compression (`fwidth`).
- Compare pre-bloom linear output against post-bloom output to test for bloom threshold kinks or blur-kernel truncation.
- Flag near-zero linear radiance (`0.0005` to `0.02`) at quad borders, where bloom gain and the `12.92x` sRGB dark-end slope create visible steps.
- Capture `drop_cam3` and `drop4_cam3` with debris temporarily hidden to confirm whether drop energy worsens an occluded clip.

Document the proven root cause with pixel-level evidence before writing the fix.

## Step 3: Build and red-green test the `check.py` glow-edge gate first

Add a gate to `three/scenes/gravity_lattice/tools/check.py` that catches hard or jagged glow boundaries on cam 3 frames:

- Do not rely on adjacent-pixel Rec. 709 luma alone. Blue carries only `7.2%` of Rec. 709 luma, and slab silhouettes create false positives.
- Measure cobalt excess (`B - max(R, G)`) alongside luma in the glow-tail region, exclude opaque occluder edges, and check both 1-to-3-pixel gradient steps and boundary curvature kinks.
- Justify each threshold from the measured signal and sRGB quantization floor.
- Run `check.py` on the unedited round-2 PNGs first. Confirm the new gate fails on `idle_cam3`, `build_cam3`, and `breakdown_cam3` at the exact defect boundary.

## Step 4: Fix the glow and cam 3 slab breakup

- **Beam glow:** Fix the proven cause so every glow edge decays smoothly in screen space from every camera and across all 5 states, including unoccluded drop states. Enforce compact support with `C1` continuity (`f = 0` and `f' = 0`) strictly inside mesh borders so post-bloom sRGB radiance falls below `1/255` before any polygon edge. Resolve any depth-intersection cut with soft depth fade, non-intersecting geometry clearance, or analytic beam-distance attenuation.
- **Cam 3 slab faces:** First diagnose why `build_cam3` slabs read flat (top-face `N dot L`, horizon-only light hiding roughness, missing top-face projection, or detail lost at 1080p). Add band-limited multi-scale strata, edge wear, per-slab tonal variation, roughness variation, and subtle normal perturbation matched to the measured 1080p cam 3 slab pixel span with `fwidth`-clamped frequencies. Scope via top-face facingness (`abs(N.y)`) and world/object-space variation so other cameras keep their look.
- Remove all temporary ablation toggles, debug outputs, and scratch baseline copies before final capture.

## Acceptance criteria

- `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes.
- `node three/kit/build.mjs three/scenes/gravity_lattice` exits `0`.
- `python3 tools/gpu_lock.py run --owner scene-colossus -- node three/scenes/gravity_lattice/tools/capture.mjs` exits `0` on WebGPU with zero console, validation, or shader errors.
- `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits `0` on the final capture, after first failing red on the round-2 cam 3 baseline.
- Unoccluded `drop_cam3` and `drop4_cam3` checks confirm no hard glow edge hides behind debris.
- Report quantitative before/after results: cam 3 glow-edge cobalt excess and luma gradients, `build_cam3` slab face contrast and inter-slab variance, 15-frame non-cam-3 diff metrics against baseline, and scene pass GPU ms.
- Visually inspect all 5 cam 3 frames and all 15 other frames; state per frame what you observe.

## Rules

- Follow `AGENTS.md`.
- One writer per area: write only inside `three/scenes/gravity_lattice/`. Never edit `three/scenes/gravity_lattice/concepts/`, `three/scenes/gravity_lattice/review/`, `three/kit/`, or files outside `three/scenes/gravity_lattice/`.
- Never commit, push, or touch git state.
- Shared machine GPU lock: run every GPU-heavy command (vork render, WebGPU capture in the shared Chrome, three-host benchmark, Magic test) as `python3 tools/gpu_lock.py run --owner scene-colossus -- <command>`, strictly one at a time on the machine.
- Shared apps and focus: use only the one shared headless Chrome and one shared three-host. Never launch your own Chrome, never let any window take focus, never run `open`.
- Show isolation: never bind show ports (UDP `9201`, `9202`, `9200`, `6454`; HTTP `9210`, `9211`, `8765`) or publish show Syphon names (`CAM_OUT - Blender`, `COLOSSUS_OUT`). No Blender, Godot, Magic, or Syphon.
- Tooling: no installs, no network, no git mutations. Use only `node`, `.venv/bin/python`, `python3`, `jq`, and read-only commands. Never use `grep` or `sed` on JSON; always use `jq`.

