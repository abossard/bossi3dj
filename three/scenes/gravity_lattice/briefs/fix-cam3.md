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

- The round 2 frames are also saved read-only in `three/scenes/gravity_lattice/out-r2/` (baseline for the red test and the 15-frame diff); do not edit it. `rm` is blocked; leave scratch files inside your folder under `runs/fix-cam3/`.
