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
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:azure-devops)

   Approval check
     └ ✗ Denied, no one to approve extension launch
       (plugin:agency-gh-app-extensions:agency-session-settings)

   Approval check
     └ ✗ Denied, no one to approve extension launch (plugin:agency-gh-app-extensions:ask-bluebird)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:cxe-pr-reviews)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:slopometer)

   Approval check
     └ ✗ Denied, no one to approve extension launch (user:work-map)

## 1. What a top professional would do that the draft does not ask for

- Diagnose the prior GPU lockup before running Chrome again. A machine-halting hang can come from host contention or from a scene payload defect. Check for runaway instances, oversized textures, degenerate geometry, or bad shader loops first.
- Audit the uncommitted code instead of trusting the handoff notes. Passing unit tests in `control.js` prove internal math, not spatial registration with `geometry.js`. Verify coordinate frames, pivot origins, instance counts, band IDs, and phase boundaries across both files.
- Enforce a CPU-verified GPU budget before the first WebGPU capture. Compute total vertices, triangles, instances, draw calls, and procedural texture bytes in Node first. Reject NaN attributes, zero-length normals, inverted winding, and singular instance matrices on CPU.
- Lock geometry, scale hierarchy, camera framing, and temporal continuity before shader polish. Confirm that cam 3 frames the abyss cleanly without near-plane clipping or an empty void. Verify deterministic, frame-rate-independent motion so the 4 s drop strip matches live playback.
- Derive `tools/check.py` gates from `briefs/build-2.md` and the Part 1 baseline (`361060a0`). Never fit thresholds to make a broken render pass.
- Bring up WebGPU in gated slices. Verify the bundle first, then run a single-frame smoke capture with zero validation errors before full strip capture.

## 2. The rawest material to start from

Do not start from the draft's status bullets or from `runs/build-2/out.md`. Start from these raw sources in order:

- **Workspace diff (read-only):** Run `git status --short`, `git diff`, and `git diff 361060a0 -- three/scenes/gravity_lattice/`. Read the exact bytes on disk instead of prose summaries.
- **Raw crash logs:** Inspect `three/scenes/gravity_lattice/runs/build-2/log/` before reading `runs/build-2/out.md`. Find the last command, console output, shader warning, or timeout before the lockup.
- **Authoritative specs and contracts:** Read `three/scenes/gravity_lattice/briefs/build-2.md`, `osc/contract.json`, `AGENTS.md`, and `GLOSSARY.md`.
- **Working Part 1 baseline:** Inspect `git show 361060a0:three/scenes/gravity_lattice/<file>` for `scene.js`, `shaders.js`, `geometry.js`, `textures.js`, `tools/capture.mjs`, and `tools/check.py`.
- **Live machine state and raw telemetry:** Check `make status`, raw Node mesh and budget numbers, Chrome and WebGPU logs, and freshly captured PNG pixels.

## 3. Specific methods and tools

- **Read-only diff and log forensics:** Use `git status`, `git diff`, and `git show` without touching git state. Query JSON files with `jq`, never `grep` or `sed`.
- **Headless CPU geometry and contract tests (`node --test`):** Run `node --test three/scenes/gravity_lattice/tests/*.test.mjs`. Add focused parametrized tests in `tests/` that exercise `geometry.js`, `textures.js`, and `control.js` together:
  - Check finite vertex attributes, valid index ranges, non-zero normals, and consistent face winding.
  - Check strict scale-tier ordering across megaslab, spine, cantilever decks, rigid clusters, fine cladding, and fractured shards.
  - Check pivot registration, finite non-singular transforms across the full drop-to-reassembly cycle, and explicit vertex, instance, draw-call, and texture-byte limits.
- **Clean bundle build (`build.mjs`):** Run `build.mjs` without the GPU lock. Require zero bundler errors, zero warnings, and zero stale Part 1 imports.
- **GPU-locked staged WebGPU bring-up (`tools/gpu_lock.py`):** Wrap every GPU command in `python3 tools/gpu_lock.py run --owner scene-colossus -- <command>`. Use the shared Chrome and shared `three-host` with no focus steal and no Blender:
  - Stage 1: capture one smoke frame with zero console, shader, WebGPU validation, or `device.lost` errors.
  - Stage 2: capture all cameras, including cam 3 abyss and the living datum seam, plus the 4 s drop strip.
  - Stage 3: run the `three-host` benchmark only when `make status` reports `fps_trustworthy` and no other GPU app runs.
- **Lock-free pixel and motion gates (`tools/check.py`):** Run `tools/check.py` on saved PNGs without the GPU lock. Measure non-black coverage, clipping bounds, cam 3 abyss structure, living datum seam modulation, and inter-frame pixel deltas across the 4 s strip.
- **Isolated visual review (`shot-reviewer`):** Build 480 px contact sheets with at most 36 tiles per call. Send them to `shot-reviewer` against the frozen `briefs/build-2.md` rubric.

## 4. Independent proof that the result is right

- **Headless Node tests:** `node --test three/scenes/gravity_lattice/tests/*.test.mjs` passes all 32 existing control tests plus the geometry, budget, pivot-registration, and timeline-continuity tests with zero skips.
- **Clean build and zero WebGPU errors:** `build.mjs` exits 0 with zero warnings. Chrome and WebGPU logs record zero JS exceptions, shader warnings, validation errors, or `device.lost` events across every capture.
- **Fresh `tools/check.py` pass:** Every gate passes on PNGs captured after the final code edit. File timestamps prove the frames are not stale, and numeric metrics confirm abyss framing, datum seam activity, and distinct 4 s drop motion.
- **Contract and Part 1 baseline check:** Automated checks confirm `osc/contract.json` compliance (0..1 continuous controls and no scene music logic). Metrics also confirm Build 2 gains over `361060a0` without regressing existing cameras.
- **Independent `shot-reviewer` verdict:** 480 px contact sheets of all cameras and the 4 s strip pass `shot-reviewer` against the frozen `briefs/build-2.md` rubric.
- **Trustworthy GPU-locked performance:** Run the benchmark under `tools/gpu_lock.py` when `make status` reports `fps_trustworthy` and no other GPU app runs. The scene meets the `briefs/build-2.md` frame-time target with zero stalls.

---

# Worker brief: Gravity Lattice build 2, continuation

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Finish Gravity Lattice build 2 as `three/scenes/gravity_lattice/briefs/build-2.md` defines it, and pass its full acceptance test. Go deeper on correctness, GPU safety, and verification. Do not add scope outside `briefs/build-2.md`.

## Mandatory rules

- **Docs and contract:** Read `AGENTS.md`, `GLOSSARY.md`, `osc/contract.json`, and `three/scenes/gravity_lattice/briefs/build-2.md` first. Continuous OSC controls stay 0..1 on the wire, and the scene owns no music logic.
- **One writer per area:** Edit only files under `three/scenes/gravity_lattice/`. Never modify other repo areas.
- **No git mutations:** Never commit, push, stage, reset, stash, or switch branches. Use read-only git commands (`git status`, `git diff`, `git show`) only.
- **Ports and Syphon isolation:** Never bind show ports (udp 9201, 9202, 6454; HTTP 9210, 9211) or publish show Syphon names (`CAM_OUT - Blender`, `COLOSSUS_OUT`) in tests or probes.
- **Shared machine and GPU lock:**
  - Run every GPU-heavy command (vork render, WebGPU capture in the shared Chrome, `three-host` benchmark, Magic test) as:
    `python3 tools/gpu_lock.py run --owner scene-colossus -- <command>`
  - Run one GPU-heavy job at a time. Never run two concurrently, and never run GPU work outside `tools/gpu_lock.py`.
  - No lock is needed for `node --test`, `build.mjs`, or `tools/check.py` on saved PNGs.
  - No window may take focus.
  - Use the one shared `three-host` and the one shared Chrome. Never launch duplicates.
  - Never start or use Blender.
  - Report FPS only when `make status` reports `fps_trustworthy` and no other GPU app runs. Never close another app to measure FPS.
- **Repo hygiene:** Keep every verification script inside the repo, never in a scratchpad. Parse JSON with `jq`, never `grep` or `sed`.

## Step 1: Start from raw material (read-only, no GPU)

The previous worker stopped when a GPU lockup forced a machine restart. Do not rely on summary notes before inspecting raw state:

1. Read `AGENTS.md`, `GLOSSARY.md`, `osc/contract.json`, and `three/scenes/gravity_lattice/briefs/build-2.md`.
2. Run `git status --short`, `git diff`, and `git diff 361060a0 -- three/scenes/gravity_lattice/` to verify exact bytes on disk.
3. Read raw logs in `three/scenes/gravity_lattice/runs/build-2/log/` before reading `runs/build-2/out.md`. Identify the last command, console error, shader warning, or resource spike before the lockup.
4. Inspect working Part 1 files via `git show 361060a0:three/scenes/gravity_lattice/<file>` for `scene.js`, `shaders.js`, `geometry.js`, `textures.js`, `tools/capture.mjs`, and `tools/check.py`.
5. Run `make status` to inspect shared-machine state.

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
4. **Visual review:** Assemble 480 px contact sheets (at most 36 tiles per call) of all cameras and the 4 s strip. Send them to `shot-reviewer` against the frozen `briefs/build-2.md` rubric. Fix any defect found by numbers or `shot-reviewer`, then re-run Steps 2 through 4 cleanly.
5. **Performance check:** Run the `three-host` benchmark under `tools/gpu_lock.py` only if `make status` reports `fps_trustworthy` and no other GPU app runs. If the GPU is shared, record that fact and omit FPS claims.

## Definition of done (independent evidence required in your final report)

- Cause or evidence from `runs/build-2/log/` regarding the prior lockup, plus exact static GPU budget numbers (vertices, triangles, instances, draw calls, texture MB).
- `node --test three/scenes/gravity_lattice/tests/*.test.mjs` output showing all tests pass after the final edit.
- `build.mjs` exit status 0 with zero errors or warnings.
- Zero console, shader, WebGPU validation, or `device.lost` errors across smoke, camera, and 4 s strip runs.
- `tools/check.py` pass output on post-final-edit PNGs, including Part 1 (`361060a0`) delta numbers.
- Passing `shot-reviewer` JSON verdict on 480 px contact sheets against the frozen `briefs/build-2.md` rubric.
- Trustworthy GPU-locked benchmark result (or an explicit note that `fps_trustworthy` was false).
- `git status --short` confirming edits stayed inside `three/scenes/gravity_lattice/` with no commits made.

