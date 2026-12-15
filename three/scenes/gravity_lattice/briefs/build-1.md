# Worker brief: Gravity Lattice production build, part 1

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` and `GLOSSARY.md`, and use only approved terms. Do not commit, push, or touch git state.

## Context

- The user picked **Gravity Lattice** for the Colossus slot of a live VJ show. Two monumental towers of tens of thousands of instanced basalt and blackened steel slabs rise from a worm's-eye view into a true black chasm. One razor-thin cobalt-indigo light plane (post-AgX OKLCH hue near 264) slices the gap. At build, slabs shear into cantilevered blocks; at drop, they detach and fall, then re-stack.
- The other slot (Planet) covers space and sky: curved forms, rings, particles, and high-chroma cyan (OKLCH 200 to 230), green, and magenta. Gravity Lattice stays earthbound, rectilinear, vertical, and low-chroma with one cobalt-indigo accent.
- Blind review (`three/scenes/gravity_lattice/review/r2-verdict.json`, rubric `review/concepts-rubric.md`) passed the concept but named three weaknesses to fix: all-grey surfaces with weak material identity; drop debris reading as plain boxes; no focal character beyond architecture. Preserve its strengths: silhouette, true black chasm, monumental perspective, narrow palette, clear state range, and fast GPU cost (concept ~1 ms, production scene pass `<= ~4 ms` at chosen scale).
- The live scene runs on `three/kit/` (v0.4: 4x MSAA scene pass, FXAA after AgX, scale 0.75 to 1.0, `?replay=`, shared headless Chrome). The kit owns renderer, HDR, bloom, AgX, dither, AA, resolution scaling (8 ms whole-frame GPU budget), OSC intake, and arbitration. Build command: `node three/kit/build.mjs three/scenes/gravity_lattice` into `dist/`.
- Controls: 15 core rows (`level`, `bass`, `beat`, `hue`, `intensity`, `strobe`, `energy`, `hit`, `shock`, `cam`, `takeover`, `build`, `breakdown`, `drop` trigger, `drop_env`) plus 6 scene rows (`shear`, `collapse`, `datum`, `glow`, `key`, `cam_speed`). Scene owns no music logic and must not re-derive scene rows from `build` or `drop`. It adds inertia, attack/decay, and physical response only.
- `/vj/cam` is core int 0 to 11. Take `min(cam, 3)` for 4 shots: `0` worm's-eye straight up the chasm, `1` low three-quarter along one tower, `2` close on the datum plane and slab edges, `3` high looking down into the abyss.
- OSC recordings: `docs/port/osc/show__drowning.jsonl.gz` (real song, core rows only) and `docs/port/osc/three_show__synthetic_sim.jsonl.gz` (simulated Magic, all three.js rows active, 10 drops). Replay URL: `?replay=/docs/port/osc/<file>&from=<song s>&still=1&t=<s>` served from repo root on an ephemeral loopback port. `?c=` holds win over replay.

## Phase 0: Ground in raw sources first

Complete these reads before writing code:

1. Check `osc/contract.json` with `jq` for all 15 core rows and 6 scene rows (`shear`, `collapse`, `datum`, `glow`, `key`, `cam_speed`). If any scene row is missing, stop and report it.
2. Read `magic/three_show_magic.py` to see the exact shaping Magic already applies to every row.
3. Read `three/kit/API.md`, `docs/port/kit-post-notes.md`, `three/kit/smoke/scene.js`, and the actual `three/kit/` renderer, AgX, bloom, and `ctx.post.gpu` source.
4. Read `three/scenes/gravity_lattice/concepts/gravity_lattice/scene.js`, `concept.md`, `concepts/shared/signal.js`, `concepts/osc_slices.json`, `review/r2-verdict.json`, and `review/concepts-rubric.md`. Inspect `concepts/out/gravity_lattice_*.png` and `three/scenes/planet/concepts/*/shots/*.png` (read-only) to see the real failure pixels and Planet's luminance and hue footprint.
5. Profile both `.jsonl.gz` recordings with `.venv/bin/python` or `python3`. Extract per-row quantiles, slew rates, silence gaps, trigger bursts, and exact timestamps for idle, build, drop edge, drop + 0.2 s, drop + 4 s, and breakdown.

## Task

1. **Pure control core and tests.**
   - Write `three/scenes/gravity_lattice/control.js` with no three.js imports and zero per-frame heap allocations.
   - Map `f` to scene state: shear, collapse wave front and per-band fall phase, datum height/ripple/split/glow, key angle, camera shot and motion, and impulses.
   - Use fixed internal substepping (`<= 1/120 s`) for exact 30/60/120 fps invariance.
   - Use asymmetric mass-weighted dynamics fit to the profiled OSC recordings: slow heavy basalt shear, sharp travelling collapse trigger, architectural gravity fall, and damped heavy re-stacking.
   - Accumulate multiple trigger edges inside one frame without losing impulse.
   - Drive autonomous idle with incommensurate slow harmonics so motion never snaps and never repeats within 20 s.
   - Clamp against NaN, Inf, whiteout, and seizure flicker: sliding 1.0 s window allowing at most 3 flashes per second and at most 2 frames near peak white.
   - Handle missing/zero scene rows gracefully so `show__drowning.jsonl.gz` (core rows only) still produces coherent motion.
   - Write parametrized tests in `three/scenes/gravity_lattice/tests/control.test.mjs` (`node --test`): corners, 30/60/120 fps trajectory equivalence, multi-edge bursts, strobe spam, 20 s idle autocorrelation non-repetition, zero-allocation sanity, and full replay of both recordings (no NaN/Inf, bounded).

2. **Production scene on the kit (`scene.js` + modules in `three/scenes/gravity_lattice/`).**
   - Build in WebGPU and TSL using `ctx.post` for exposure, bloom, and grade.
   - **Material identity:** Calibrate honed/fractured basalt (dielectric F0 0.04, dark linear albedo, rough cleaved facets, strata) against blackened steel (high metalness, tight brushed roughness, worn chamfer edges). Use zero ambient floor lift so shadows drop to linear black.
   - **Analytic datum lighting:** Evaluate closest-point ribbon specular and diffuse response from the live datum plane (height, tilt, ripple, split width, intensity) directly in TSL, plus a raking `key` light. Tune linear emissive/light chromaticity so rendered post-AgX cobalt lands near OKLCH hue 264, clear of 200 to 230 cyan, green, and magenta.
   - **Structural slab kit and scale:** Build 2 to 4 low-poly bevelled, stepped slab profiles with explicit chamfer normals and crevice AO masks. Establish scale across all 4 shots with modular structural strata, shadow reveals, and subtle architectural markers; verify no camera clips into geometry across extreme states.
   - **Causal GPU collapse and debris:** Keep all per-slab transforms on the GPU (vertex/compute TSL from static instanced buffers + uniforms; zero per-slab CPU loops). On drops, slabs detach from real tower slots (leaving visible voids), tumble with off-center mass-scaled inertia under 80 to 150 m scale gravity, shed localized fractured shards and dust that catch light only inside the cobalt beam, and re-stack into voids with damped mass settling.
   - **Focal character:** Make the datum plane the active tectonic seam (rippling, scanning, splitting under shear, leaving lagging glow on passed strata, and initiating the collapse wave). Argue your design choice in `README.md`.
   - **Shader-level antialiasing:** Add `fwidth` geometric specular AA (roughness variance clamping), Nyquist fade-out on fine procedural strata/brushed steel, and pixel-footprint-clamped datum width (`>= 1.5 px` at internal scale with energy-conserving distance fade).
   - **Budget and warm-up:** Pre-compile every material, camera, and pass variant at init via `renderer.compileAsync`. Keep the scene pass `<= ~4 ms` GPU at chosen scale (`ctx.post.gpu`) with no compile stall on the first drop or first cut. Include a clean value-pass mode (linear greyscale, no bloom, no grade).

3. **Automated capture, forensics, and visual iteration.**
   - Write `three/scenes/gravity_lattice/tools/capture.mjs`. Start or attach to shared headless Chrome (`python3 tools/chrome_shared.py start`, CDP `127.0.0.1:19222`), open and close only your own tabs, and serve repo root on an ephemeral loopback port.
   - Capture to `three/scenes/gravity_lattice/out/` from `three_show__synthetic_sim.jsonl.gz` at profiled timestamps:
     - 20 stills at 1920x1080: idle, build, drop (0.2 s after drop edge), drop + 4 s, and breakdown for cams 0 to 3.
     - Matching value-pass frames (greyscale, no bloom, no grade).
     - A 12-frame motion strip at 0.25 s step across a drop.
     - 480 px contact sheet(s) for review.
   - Record `ctx.post.gpu` stats (median, p95, first drop frame, first cut frame) and assert backend `webgpu` with zero console, page, or WebGPU errors.
   - Write `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` to compute per-frame and strip checks:
     - Luma `p1`, `p5`, `p99`, share `< 0.05`, and clipped share.
     - Post-AgX OKLCH hue/chroma audit on chromatic and neutral pixels.
     - Additive composite clipping over real Planet stills (`three/scenes/planet/concepts/*/shots/*.png`, read-only).
     - Spatial/edge structural delta across states in the value pass (proving geometry moved, not just exposure).
     - Strip frame-to-frame mean-luma jump and isolated-pixel temporal shimmer check on bevels.
   - Iterate from numbers first, then inspect your own contact sheets and stills against `r2-verdict.json` and `concepts-rubric.md` until every frame holds up as a film VFX still before blind review.

## Acceptance test

- `node --test three/scenes/gravity_lattice/tests/` passes.
- `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
- `node three/scenes/gravity_lattice/tools/capture.mjs` exits 0 with backend `webgpu` and zero console, page, or WebGPU errors.
- `.venv/bin/python three/scenes/gravity_lattice/tools/check.py` exits 0 with:
  - `p1 = 0` and `p5 <= 0.02` on every frame.
  - Clipped share `<= 1%` on every frame.
  - Additive over Planet stills adds `< 5%` clipped pixels.
  - Post-AgX cobalt pixels cluster near OKLCH hue 264, away from cyan (200 to 230), green, and magenta; stone/steel stay low-chroma.
  - Value pass shows real structural/edge delta across states.
  - Drop strip has no frame-to-frame mean-luma jump `> 0.25` except on the drop edge, and no isolated-pixel bevel shimmer.
- Reported `ctx.post.gpu` scene pass ms (median, p95, first drop, first cut) stays `<= ~4 ms` (indicative on a loaded machine) with no first-drop or first-cut stall.
- `three/scenes/gravity_lattice/README.md` documents the scene, focal character rationale, every control row and on-screen effect, the 4 shots, GPU budget, and build/capture/test commands.

## Rules

- Write only inside `three/scenes/gravity_lattice/`, never inside `three/scenes/gravity_lattice/concepts/`. List any kit, contract, or host requests in your final message.
- Ports: never bind udp `9200`, `9201`, `9202`, `6454` or http `8765`, `9210`, `9211`. No Syphon. No `three-host` window, headless only.
- Windows: use only the shared headless Chrome (`127.0.0.1:19222`). Never launch your own Chrome, never open a visible window, never run `open`, and never steal focus.
- No Blender in any form (`blender -b` included). No Godot or Magic.
- No package installs, no network access, no git commands that alter state. Shell tools: `node`, `.venv/bin/python`, `python3`, `jq`, and read-only commands. Read JSON with `jq`, never `grep` or `sed`.
- Final message: what you built, test output tail, `check.py` table, GPU ms (median, p95, first drop, first cut), kit/contract/host requests, and anything not met.

