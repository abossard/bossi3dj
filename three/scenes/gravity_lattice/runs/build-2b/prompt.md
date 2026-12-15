# Worker brief: Gravity Lattice build 2, continuation

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Finish Gravity Lattice build 2 as `three/scenes/gravity_lattice/briefs/build-2.md` defines it, and pass its full acceptance test. Go deeper on correctness, GPU safety, and verification. Do not add scope outside `briefs/build-2.md`.

## Mandatory rules

- **Docs and contract:** Read `AGENTS.md`, `GLOSSARY.md`, `osc/contract.json`, and `three/scenes/gravity_lattice/briefs/build-2.md` first. Continuous OSC controls stay 0..1 on the wire, and the scene owns no music logic.
- **One writer per area:** Edit only files under `three/scenes/gravity_lattice/`. Never modify other repo areas.
- **No git:** git commands are blocked for you. The part 1 files (commit 361060a0) are copied to `three/scenes/gravity_lattice/runs/build-2b/part1/`, and the diff of the stopped run against part 1 is `runs/build-2b/diff-since-part1.patch`.
- **Ports and Syphon isolation:** Never bind show ports (udp 9201, 9202, 6454; HTTP 9210, 9211) or publish show Syphon names (`CAM_OUT - Blender`, `COLOSSUS_OUT`) in tests or probes.
- **Shared machine and GPU lock:**
  - Run every GPU-heavy command (vork render, WebGPU capture in the shared Chrome, `three-host` benchmark, Magic test) as:
    `python3 tools/gpu_lock.py run --owner scene-colossus -- <command>`
  - Run one GPU-heavy job at a time. Never run two concurrently, and never run GPU work outside `tools/gpu_lock.py`.
  - No lock is needed for `node --test`, `build.mjs`, or `tools/check.py` on saved PNGs.
  - No window may take focus.
  - Use the one shared `three-host` and the one shared Chrome. Never launch duplicates.
  - Never start or use Blender.
  - No fps benchmark in this run; `make` is blocked for you.
- **Repo hygiene:** Keep every verification script inside the repo, never in a scratchpad. Parse JSON with `jq`, never `grep` or `sed`.

## Step 1: Start from raw material (read-only, no GPU)

The previous worker stopped when a GPU lockup forced a machine restart. Do not rely on summary notes before inspecting raw state:

1. Read `AGENTS.md`, `GLOSSARY.md`, `osc/contract.json`, and `three/scenes/gravity_lattice/briefs/build-2.md`.
2. Read `runs/build-2b/diff-since-part1.patch` and the files on disk to verify exact state.
3. Read raw logs in `three/scenes/gravity_lattice/runs/build-2/log/` before reading `runs/build-2/out.md`. Identify the last command, console error, shader warning, or resource spike before the lockup.
4. Inspect the working part 1 files in `runs/build-2b/part1/` (`scene.js`, `shaders.js`, `geometry.js`, `textures.js`, `control.js`, `tools/capture.mjs`, `tools/check.py`, `README.md`).
5. Run `python3 tools/gpu_lock.py status` to see who holds the GPU.

## Expected checkout state to verify against the diff

- **Done and uncommitted:** `control.js` (bands, cantilevers, suspended drift, staggered ballistic calving, shatter, dust, re-assembly) and `tests/control.test.mjs` (`node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes 32 of 32). Keep both; change them only if the scene contract requires it, and keep all tests green.
- **Half done:** `geometry.js` (`createMonolithMegaslab`, `createMachinedSteelSpine`, `createCantileverFloorDeck`, `createRigidClusterAssembly`, `createFineCladdingModule`, `createFracturedShardGeometry`, `buildArchitectureLayout`, instanced builders) and `textures.js`.
- **Not started (currently broken against the Part 1 geometry API):** `shaders.js`, `scene.js`, cam 3 abyss shot, living datum seam, `tools/capture.mjs` (4 s strip after the drop), new `tools/check.py` gates, and `README.md`.

## Step 2: Finish CPU geometry, textures, and contract invariants (no GPU lock)

1. Audit `control.js`, `geometry.js`, and `textures.js` against `briefs/build-2.md` and `osc/contract.json`. Verify coordinate frames, pivot origins, instance counts, band and cluster IDs, datum seam bounds, and phase timing.
2. Complete `geometry.js` and `textures.js` to match `control.js` cleanly.
3. Add focused parametrized tests in `tests/` (matching existing test style) that verify on CPU before any GPU run:
   - Finite vertex positions, normals, and UVs (no `NaN` or `Infinity`), valid index bounds, non-zero normals, and consistent winding.
   - Strict scale-tier bounding-box ordering across megaslab, spine, cantilever decks, rigid clusters, fine cladding, and fractured shards.
   - Pivot registration between `geometry.js` and `control.js`, plus finite non-singular instance transforms across rest, pre-drop drift, 0 to 4 s post-drop calving, shatter, dust, and re-assembly with zero teleport discontinuities.
   - Explicit GPU-safe budget totals (vertices, triangles, instances, draw calls, and procedural texture MB) to prevent another GPU lockup.
4. Run `node --test three/scenes/gravity_lattice/tests/*.test.mjs` and confirm all tests pass.

## Step 3: Wire shaders, scene, capture, checks, and docs (no GPU lock)

1. Implement `shaders.js` (including the living datum seam) and `scene.js` (including the cam 3 abyss shot) on the new geometry and texture API. Keep animation evaluation deterministic and frame-rate independent so the 4 s drop strip matches live playback.
2. Run `build.mjs` and confirm exit code 0 with zero warnings or unresolved imports.
3. Update `tools/capture.mjs` to capture all required cameras and the 4 s post-drop strip.
4. Implement the new `tools/check.py` gates derived from `briefs/build-2.md` and the Part 1 `361060a0` baseline. Gates must reject black or stale frames, empty or near-clipped cam 3 abyss framing, an inactive datum seam, and missing or static motion across the 4 s strip.
5. Update `README.md` to document the completed build 2 scene, cameras, and verification flow.

## Step 4: Staged GPU verification (strictly under `tools/gpu_lock.py`)

1. **Smoke frame first:** Run a single-frame WebGPU smoke capture under `python3 tools/gpu_lock.py run --owner scene-colossus -- <command>`. Require zero JS console errors, zero shader compile warnings, zero WebGPU validation errors, and zero `device.lost` events before continuing.
2. **Full capture:** Capture all cameras (including cam 3 abyss and the living datum seam) and the 4 s post-drop strip under `tools/gpu_lock.py`.
3. **Numeric gates (no lock):** Run `tools/check.py` on the freshly saved PNGs. Confirm PNG timestamps are newer than the final source edit, and compare baseline metrics against `361060a0`.
4. **Visual review:** Assemble the 480 px contact sheets of part 1 (`sheet_beauty`, `sheet_value`, `sheet_planet_mix`, `sheet_strip`). Look at them and the stills yourself against the frozen rubric `review/production-rubric.md` and the round 1 failures in `review/production-r1-verdict.json`. Fix any defect, then re-run Steps 2 through 4 cleanly. A blind reviewer judges after you finish.
5. **Performance:** report the scene pass GPU ms from `window.__kit.post.gpu` (median, p95, first drop, first cut) during the locked capture; no fps benchmark.

## Definition of done (independent evidence required in your final report)

- Cause or evidence from `runs/build-2/log/` regarding the prior lockup, plus exact static GPU budget numbers (vertices, triangles, instances, draw calls, texture MB).
- `node --test three/scenes/gravity_lattice/tests/*.test.mjs` output showing all tests pass after the final edit.
- `build.mjs` exit status 0 with zero errors or warnings.
- Zero console, shader, WebGPU validation, or `device.lost` errors across smoke, camera, and 4 s strip runs.
- `tools/check.py` pass output on post-final-edit PNGs, including Part 1 (`361060a0`) delta numbers.
- Your own per-criterion judgement against `review/production-rubric.md`, one line each.
- Scene pass GPU ms from the locked capture.
- The list of files you changed, all inside `three/scenes/gravity_lattice/`, and any kit, contract or host requests.

