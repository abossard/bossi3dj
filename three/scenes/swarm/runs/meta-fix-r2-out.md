Reading the swarm concept files, round 1 review, tools, and repo contract to ground the deeper brief.

Reading `swarm` implementation files, verification scripts, and review tools to ground the analysis.

I have read the round-1 rubric, verdict, `CONCEPT.md`, `check.py`, `controls.js`, `mix.py`, and `capture.mjs`. Next, I will inspect the swarm shader/simulation code (`scene.js`, `simulation.js`, `main.js`), `sheet.py`, `extract_traces.py`, and the shared kit API to ground the analysis in the real pipeline.

Checking the kit contract, OSC wire recordings, trace extractor, and companion slot (`gravity_lattice`) so the analysis rests on exact repo facts.

Inspecting the kit post-chain notes, the Magic mixer setup, Gravity Lattice's color and spatial metrics, and Swarm's current capture telemetry to ground the diagnosis in raw files.

### (1) What a top professional would do here that the brief does not ask for

- **Remove the round-1 architectural crutches first.** In `scene.js`, `swarmPass` renders all particles at `0.55x` and applies a 9-tap blur, while an analytical `ringMesh` draws the rings. In `simulation.js`, `limbGuard`, `poleGuard`, `pLen <= 1.028`, and ring displacement `<= 0.006` block silhouette breakup.
- **Match `three/kit`'s single-pass pipeline now.** `three/kit/runtime/post.js` runs one 4x MSAA HDR pass (scale `>= 0.75`), Jimenez bloom, AgX, FXAA, and dither. It has no second blurred particle pass. Designing for one pass now keeps the look intact after the production port.
- **Build real optical and particle scale hierarchy.** Use a power-law size mix (hero chunks, clumped streams, fine dust) with back-lit Henyey-Greenstein forward scattering, a dark unlit Planet face, and a sharp planetary umbra across the rings. Avoid uniform additive fog.
- **Close four gameable test loopholes in the draft brief:**
  - *Camera-faked `1 - SSIM`:* round 1 already scores `0.468` (calm vs build) and `0.510` (calm vs drop) solely because the camera zooms and orbits. Measure structural difference with camera framing held equal across states.
  - *Noise- or star-faked particle counts:* whole-frame 3x3 local maxima (`>= 1500`) pass on 1 px noise or the 11,788 background stars. Count multi-pixel blobs (`>= 2 px` diameter) inside the Planet-and-ring region only, and require low isolated-pixel shimmer in motion.
  - *HSV vs OKLCH hue blind spot:* `mix.py` checks HSV on two state pairs only. Check true OKLCH hue in `check.py` across all four primary states and an 8-step `/vj/hue` sweep `[0, 1)` so live hue rotation never enters `230..290` deg.
  - *Global fill hiding lower-half sprawl:* round 1 already keeps global `luma > 0.05` low, yet its rings still drown Gravity Lattice (`production-r1-verdict.json` C7). Check lower-half fill, focal-peak concentration, and mixes against Gravity Lattice's production frames too.
- **Drive transitions from shared `three/kit` core rows.** `magic/three_show_magic.py` sends core rows (`/vj/level`, `/vj/bass`, `/vj/beat`, `/vj/intensity`, `/vj/shock`, `/vj/strobe`, `/vj/energy`, `/vj/hit`, `/vj/hue`, and song rows), not legacy `/vj/height` or `/vj/fog`. Structural change must hold even when `/vj/height` stays fixed.
- **Cut Apple Silicon TBDR overdraw.** Replace 524k bloated `minPx 3.6` sprites and the extra blur pass with fewer, sharper, depth-occluded particles in one pass.

### (2) Rawest material they would start from

- **Current implementation and clamps:** `three/scenes/swarm/concepts/swarm/{scene.js,simulation.js,controls.js,main.js,extract_traces.py,check.py}`.
- **Round-1 pixels and telemetry:** `three/scenes/swarm/concepts/swarm/shots/*.{png,json}` and `three/scenes/swarm/review/round1/{swarm-sheet.png,swarm-mix-calm.png,swarm-mix-drop.png}`.
- **Production kit pipeline:** `three/kit/API.md` and `three/kit/runtime/post.js`.
- **Live OSC and Magic mix:** `osc/contract.json`, `magic/three_show_magic.py` (`SceneMix` crossfade and live row table), `docs/port/osc/show__drowning.jsonl.gz`, and `docs/port/osc/three_show__synthetic_sim.jsonl.gz`.
- **Companion slot ground truth:** `three/scenes/gravity_lattice/concepts/out/gravity_lattice_{idle,build,drop,hero}.png`, `three/scenes/gravity_lattice/out/beauty/{idle,build,drop}_cam{0,1,2}.png`, `three/scenes/gravity_lattice/out/check_report.json`, and `three/scenes/gravity_lattice/review/production-r1-verdict.json`.
- **Capture and mix scripts:** `three/scenes/swarm/tools/{capture.mjs,sheet.py,mix.py}`.

### (3) Specific methods and tools they would use

- **Single-pass WebGPU/TSL lookdev:** one HDR pass (`scale >= 0.75`) with matte obsidian core occluder, compute-driven multi-scale particle splats (optional instanced hero shards), Henyey-Greenstein back-lit scattering, thresholded bloom, AgX, and Bayer/IGN dither.
- **Energy-conserving anti-aliased splatting:** clamp sprite size to `max(desiredSize, worldPerPx * minPx)` (`minPx >= 2.0`) and scale radiance by `(desiredSize / clampedSize)^2` with smooth radial falloff.
- **OKLCH-bounded hue wheel:** map `/vj/hue` in `[0, 1)` cleanly around a warm arc (sodium gold, amber, ivory white, optional cool accent `<= 190` deg), never crossing `230..290` deg.
- **Camera-locked and hue-sweep probes:** add `?lockCam=1` (or diagnostic states `calm_locked`, `build_locked`, `drop_locked`) and hue-sweep captures (`hue0..hue7`) through `capture.mjs`, checked in `check.py` with `.venv/bin/python` (NumPy/PIL).
- **ROI blob, shimmer, and dual-slot mix analysis:** detect resolved particle blobs inside the Planet-and-ring bounding mask (excluding far stars), measure isolated single-pixel shimmer across `motion0..motion5`, compute exact sRGB-to-OKLCH hue histograms, and run `mix.py` plus 50/50 crossfade and additive contrast checks against Gravity Lattice frames.

### (4) What, other than you or me, would show the result is right

- **True structural change at locked camera:** with identical camera framing across `calm`, `build`, and `drop`, mean-luma-matched `1 - SSIM`, limb-silhouette excursion, and ring radial spread rise clearly from `calm` to `build` to `drop`.
- **Resolved, flicker-free particles on the subject:** multi-pixel blobs (`>= 2 px`, excluding stars) inside the Planet-and-ring ROI rise strongly in `build` and `drop`, while `motion0..5` keeps isolated single-pixel shimmer fraction near zero.
- **Focal hierarchy and lower-half headroom:** global `luma > 0.05` stays `<= 0.35`, lower-half fill stays compact with dark borders, Planet face stays near black, and one concentrated eclipse peak creates high `p99.9 / p90` luma contrast.
- **Zero OKLCH collision and clean two-slot mixes:** chromatic pixels inside OKLCH `230..290` deg stay `<= 0.01` across all primary states and the full `/vj/hue` sweep; `mix.py` gives `hue_overlap <= 0.10` and `add_clip <= 0.05` against both concept and production Gravity Lattice frames, and 50/50 crossfade keeps Lattice's vertical piers legible.
- **Single-pass kit parity and hardware proof:** one scene pass (no `0.55x` blur pass), zero console errors or warnings, `backend: "webgpu"`, bit-exact `drop` recapture, core-row-driven state transitions, and `p50Ms <= 5.0` at 1920x1080.
- **Independent visual pass:** `shot-reviewer` passes all items on the frozen rubric `three/scenes/swarm/review/concepts-rubric.md` after this worker finishes.

## Rewritten prompt

# Worker brief: swarm fix round 2

Repo `bossi3dj` (cwd), branch `integration/presentable`. Read `AGENTS.md` and `GLOSSARY.md` first. You improve ONE existing concept page, `three/scenes/swarm/concepts/swarm/`. The user picked this concept for the live show's Planet slot ("the one with the rings"). After this round it ports directly into `three/kit`, so the look and render structure decided here must survive that port unchanged.

## Step 1: Inspect the raw source material before changing code

Read these primary files on disk rather than relying on summaries:

1. **Current swarm implementation and telemetry:** read every file in `three/scenes/swarm/concepts/swarm/` (`index.html`, `main.js`, `scene.js`, `simulation.js`, `controls.js`, `CONCEPT.md`, `check.py`, `extract_traces.py`, `shots/*.json`) and inspect the round-1 PNGs (`shots/{calm,build,drop,stress}.png`, `three/scenes/swarm/review/round1/{swarm-sheet.png,swarm-mix-calm.png,swarm-mix-drop.png}`). Note why round 1 failed in code: `scene.js` renders particles into a `0.55x` `swarmPass` and blurs them with a 9-tap PSF while an analytical `ringMesh` carries the rings; `simulation.js` suppresses breakup with `limbGuard`, `poleGuard`, `pLen <= 1.028`, and ring displacement `<= 0.006`.
2. **Production kit pipeline:** read `three/kit/API.md` and `three/kit/runtime/post.js`. `three/kit` renders ONE `scene` and `camera` into a single 4x MSAA `rgba16float` pass (`scale` floor `0.75..1.0`), then Jimenez bloom, render-res AgX + sRGB, FXAA, and dither. It has no second blurred particle pass.
3. **Live OSC contract and Magic mix:** read `osc/contract.json` and `magic/three_show_magic.py` (how `SceneMix` crossfades `PLANET_OUT` and `COLOSSUS_OUT`, and which OSC rows are sent live; note legacy `/vj/height` and `/vj/fog` are not in `three_show_magic.py`).
4. **Companion slot ground truth and rubric:** read `three/scenes/swarm/review/concepts-rubric.md`, `three/scenes/swarm/review/round1/verdict.md`, `three/scenes/swarm/tools/{capture.mjs,sheet.py,mix.py}`, `three/scenes/gravity_lattice/out/check_report.json`, and `three/scenes/gravity_lattice/review/production-r1-verdict.json` (see C7). Inspect Gravity Lattice's frames: `three/scenes/gravity_lattice/concepts/out/gravity_lattice_{idle,build,drop,hero}.png` and `three/scenes/gravity_lattice/out/beauty/{idle,build,drop}_cam{0,1,2}.png`.

## Step 2: Fix the architecture and look inside `three/scenes/swarm/concepts/swarm/`

1. **Single-pass kit-compatible rendering (remove the blur crutch):**
   - Remove the `0.55x` `swarmPass` and 9-tap PSF blur. Render the Planet core, atmosphere, rings, and particles in ONE HDR `scene` pass at `internalScale >= 0.75` through thresholded bloom, `AgXToneMapping`, `SRGBColorSpace`, and dither.
   - Replace the smooth analytical `ringMesh` dominance with actual compute-simulated ring particles (keep any backing dust sheet faint and subordinate so particles carry the ring identity).
   - Reduce fragment overdraw for Apple Silicon TBDR by choosing a lean, sharp particle budget instead of 524k overlapping oversized quads.
2. **Make the rings hero and the swarm unmistakably discrete at 1080p:**
   - Build a power-law size and luminance hierarchy: a small set of hero rock/debris chunks (`3.5..10 px`), mid-size clumped streams (`2.2..4 px`), and fine dust (`1.8..2.4 px`).
   - Enforce genuine structural transformation driven by shared core rows (`/vj/level`, `/vj/bass`, `/vj/beat`, `/vj/intensity`, `/vj/shock`, `/vj/strobe`, `/vj/energy`, `/vj/hit`), not camera zoom or `/vj/height`:
     - `calm`: near-solid dark Planet, dense calm ring bands with a clean umbra.
     - `build`: rings separate into spiral streams, wakes, and dense clumps; debris particles lift visibly off the Planet limb and ring planes.
     - `drop`: shock fronts shear both the Planet crust and the rings (remove the `pLen <= 1.028` and `0.006` ring clamps); discrete fragments fly outward along curved trajectories and then reform under gravity.
     - `stress` (all controls max, overlapping shocks): intense composed chaos with visible fragments, zero white-out, zero NaN blocks.
3. **One concentrated focal peak (back-lit eclipse optics):**
   - Light from behind the Planet limb to create one bright eclipse flare / sunlit crescent rim and forward-scattering ring arc (Henyey-Greenstein phase gain on ring particles near the sun vector).
   - Keep the Planet's near face dark (subtle warm night-side city clusters only, never noisy speckle) and carve a crisp shadow umbra across the far rings. Verify clear 3-stop value hierarchy in the luma row.
4. **Compact framing and lower-half headroom:**
   - Keep bright structure a minority of the frame with large true-black margins on all four borders in every state.
   - Do not push the rings across the lower half of the frame at `drop` or `stress`. Keep framing steady across states so structural change comes from the swarm itself, not camera zoom.
5. **Warm OKLCH-safe palette across the full `/vj/hue` wheel:**
   - Palette: sodium gold, deep amber, ember copper, and warm ivory-white highlights; city lights warm. Any cool accent must stay at OKLCH hue `<= 190` deg.
   - Forbidden band: zero chromatic output in OKLCH hue `230..290` deg (Gravity Lattice's cobalt band, centered near `264` deg).
   - Map `/vj/hue` in `[0, 1)` smoothly and continuously (shortest-arc unit-circle filter, zero seam jump across `0.997 -> 0.000`) within a range that never enters OKLCH `230..290` deg, including in `stress`.
6. **Zero sub-pixel twinkle or crawl:**
   - Filter every particle, city cluster, and star with energy-conserving screen-space footprint clamping (`clampedSize = max(desiredSize, worldPerPx * minPx)`, `minPx >= 2.0`, radiance scaled by `(desiredSize / clampedSize)^2`) and smooth radial falloff kernels.
7. **Update `CONCEPT.md`:** document the single-pass architecture, particle size tiers, eclipse lighting math, OKLCH hue mapping, core-row signal bindings, and measured GPU budget.

## Step 3: Acceptance tests (update `check.py` and iterate until all pass)

Add diagnostic URL options or states in `main.js` if needed (for example `?lockCam=1` for camera-locked structural checks and `hue0..hue7` for an 8-step `/vj/hue` sweep). Run `capture.mjs`, `sheet.py`, and `check.py` from repo root and pass every gate below:

1. **Existing round-1 gates:** `capture.mjs` exits 0 for `calm,build,drop,stress`, `idle`, `motion0..motion5`, and `shock0..shock2`; `ready: true`, zero console errors and warnings, `backend: "webgpu"`, bit-exact `drop.png` recapture, strictly rising mean luma (`calm < build < drop`), `clip <= 0.03` in every state, black floor (`luma < 0.02 >= 0.25`), smooth `shock0..shock2` impact and decay, and zero cold-switch compile hitch.
2. **True structural change (no camera-zoom cheat):** with camera framing locked identically across `calm`, `build`, and `drop` (as well as on the normal captures), mean-luma-matched `1 - SSIM` is `>= 0.30` for `calm` vs `build` and `>= 0.45` for `calm` vs `drop`. Also verify rising physical dispersion (limb excursion or ring radial spread) from `calm` to `build` to `drop`.
3. **Resolved discrete particles (not noise, not stars):** inside the Planet-and-ring bounding ROI (excluding far background stars) at 1920x1080, count isolated local maxima (3x3 peak `>= 0.08` above 5x5 mean) whose connected bright blob spans `>= 2 px` diameter (rejecting 1 px speckle). Count must be `>= 1500` in `build` and `drop` and strictly higher in `build`/`drop` than in `calm`.
4. **Temporal stability without twinkle:** across `motion0..motion5`, keep Laplacian delta low and steady (`lap_ratio < 1.65`) and keep isolated single-pixel temporal shimmer fraction near zero (`< 0.001` of pixels flipping sharply relative to neighbors).
5. **Frame fill, lower-half headroom, and focal peak:**
   - Global share of pixels with `luma > 0.05` is `<= 0.35` in every primary state.
   - Lower-half share of pixels with `luma > 0.05` is `<= 0.35` in `drop` and `stress`, with dark border margins.
   - Focal concentration: in every primary state, `p99.9` luma clearly exceeds midtones (`p99.9 / max(p90, 0.05) >= 3.0`) and the Planet face center remains dark.
6. **OKLCH compliance and real two-slot mix:**
   - Compute exact linear-sRGB to OKLCH in `check.py`. Chromatic pixels (`C > 0.04`) with OKLCH hue in `230..290` deg must be `<= 0.01` in `calm`, `build`, `drop`, `stress`, and across an 8-step `/vj/hue` sweep (`0.0, 0.125, ..., 0.875`).
   - Run `.venv/bin/python three/scenes/swarm/tools/mix.py <state>.png <lattice>.png <out>` for `calm` vs `gravity_lattice_idle.png`, `drop` vs `gravity_lattice_drop.png`, and against Gravity Lattice's production frames `three/scenes/gravity_lattice/out/beauty/{idle,drop}_cam1.png`: `hue_overlap <= 0.10`, `add_clip <= 0.05`, and 50/50 crossfade keeps `clip <= 0.03` with clear silhouette contrast at 240x135 grayscale.
7. **GPU budget:** `p50Ms <= 5.0` at the capture state (indicative on a shared GPU; report `p50Ms`, `p95Ms`, `gpuRenderMs`, `gpuComputeMs`, `drawCalls`, and `particleCount`).

Inspect your own full-size PNGs, luma row, and mix sheets, and iterate on visual craft, not only numbers. Do not write or claim a `shot-reviewer` verdict; the reviewer runs after you.

## Rules

- **One writer per area:** write only inside `three/scenes/swarm/concepts/swarm/`. Touch no other folder.
- **No commits by the worker:** no git commands that write state, no commits, no package installs, no network access.
- **One shared headless Chrome and no windows:** use only `three/scenes/swarm/tools/capture.mjs` (it attaches to the shared headless Chrome and opens and closes its own tab). Never start a browser, `open`, a viewer, `three-host`, Blender, Godot, or Magic. Nothing may open a window.
- **Ports:** never bind udp `9200` to `9202`, `9210`, `9211`, `6454`, `19201`, `19210`, or `19222`.
- **Procedural content only:** generate all geometry, buffers, and textures in code; use no downloaded assets.
- **Final message:** state what changed and list the check numbers; credits are logged by the caller.

