Inspecting the repo's existing planet tools, OSC recordings, contract, and host setup so the critique and rewritten brief stay grounded in what is actually in the codebase.

Inspecting the Planet capture/metrics tools, OSC contract, Magic mix setup, and WebGPU host notes to ground the analysis in the actual repo artifacts.

Checking the planet brief context, Magic show mix, Colossus comparison artifacts, and the raw recorded OSC log structure.

### (1) What a top professional would do here that the brief does not ask for

- **Verify temporal stability in motion, not only on four frozen stills.** The rejected Blender planet passed on stills and strobed live. A senior shader engineer captures a short burst of consecutive `1/60 s` frames during smooth motion with no triggers (plus a burst across a `/vj/shock` hit) and builds analytic anti-aliasing (`fwidth`, cone-filtered stars and rings) and dark-gradient dithering into the shader from the start.
- **Drive states from real recorded show windows, not invented curves.** In `show__drowning.jsonl.gz`, `/vj/height` moves only across `0.237..0.336`, `/vj/intensity` across `0.32..0.58`, `/vj/fog` across `0.29..0.46`, `/vj/hue` jumps across the `0.997 -> 0.000` seam, `/vj/bass` steps by up to `0.63` in 10 ms, and `/vj/shock` fires overlapping 50 ms pulses every `0.35..0.9 s`. A pro slices real contiguous windows out of the recording, pre-rolls them so envelopes and overlapping shocks settle, smooths hue on the unit circle, and maps transfer curves to the real active bands rather than idealized `0..1` sweeps.
- **Work value-first in the live kit's exact color pipeline.** A pro matches `three/kit` (`AgXToneMapping`, `SRGBColorSpace`, linear HDR `RenderPipeline` with thresholded `bloom`), checks silhouette and 3-stop value hierarchy at 240 px grayscale before tuning bloom or hue, and bases each concept on physical light transport rather than cosmetic noise.
- **Separate calm, build, and drop structurally.** Changing only exposure or emissive gain turns four states into one frame at four brightness levels. A pro changes form, density, turbulence, and framing so the states stay distinct even after matching their mean luminance.
- **Test real two-deck compositing against the companion slot.** A flat `+0.35` grey check misses spatial clashes and muddy midtones. A pro composites the concept frames with actual Colossus material under 50/50 crossfade and additive blend to verify headroom and silhouette separation.
- **Measure honest GPU pass scaling and cold-switch cost.** A pro pre-warms pipelines with `compileAsync`, holds simulation time frozen during benchmarking so the captured still stays exact, reports warmed `p50` and `p95` times alongside hardware WebGPU timestamp queries when exposed, and verifies that switching states triggers zero shader recompiles.

### (2) Rawest material they would start from

- **Recorded show packets and Magic's generator math:** `docs/port/osc/show__drowning.jsonl.gz` (all 261,523 packets of a 287 s live run), `three/scenes/planet/tools/osc_stats.py`, `three/scenes/colossus/tools/osc_profile.drowning.json`, `magic/synthwave_magic.py` (the exact `Out*` equations), and `osc/contract.json`.
- **Live kit and host pipeline:** `three/kit/API.md`, `three/kit/runtime/kit.js` (`WebGPURenderer`, `AgXToneMapping`, `SRGBColorSpace`, `compileAsync`, shared core rows), and `docs/port/gate0b-notes.md`.
- **Installed `three@0.187.0` TSL modules:** `three/node_modules/three/build/three.webgpu.js`, `three.tsl.js`, and `three/node_modules/three/examples/jsm/tsl/` (`display/BloomNode.js`, `display/FSR1Node.js`, `math/Bayer.js`, `math/curlNoise.js`, `utils/Raymarching.js`, `utils/SoftParticles.js`).
- **Capture and grading tools:** `three/scenes/planet/tools/capture.mjs`, `three/scenes/planet/tools/sheet.py`, and `three/scenes/planet/tools/smoke/index.html`.
- **Visual floor and companion-slot material:** `docs/port/look/planet-baseline.jpg`, `three/scenes/planet/review/baseline-defects-rubric.md`, `docs/port/look/colossus-baseline.jpg`, `three/scenes/colossus/review/concepts-rubric.md`, and `magic/show_magic.py`.

### (3) Specific methods and tools they would use

- **Real-trace extraction:** a small stdlib Python script inside the concept folder that slices three 8 to 10 s windows (calm/breakdown, build, drop) from `docs/port/osc/show__drowning.jsonl.gz` into a deterministic `traces.json` fixture, replayed at fixed `1/60 s` through asymmetric attack/release filters, shortest-arc hue smoothing, and an overlapping shock buffer (plus a synthetic `stress` state and a `30 s` idle silence test).
- **WebGPU/TSL lookdev matching `three/kit`:** `WebGPURenderer` (`AgXToneMapping`, `SRGBColorSpace`, `trackTimestamp: true`), `THREE.RenderPipeline` with `pass(scene, camera)` and thresholded `bloom` (`BloomNode.js`), optional `fsr1` (`FSR1Node.js`) for `0.5` to `0.75` internal scaling, `Bayer.js` or blue-noise dithering in dark gradients, shader-level analytic AA (`fwidth` and cone-filtered features), zero per-frame JS allocations, and `compileAsync` warmup.
- **Value-first iteration:** checking desaturated luma thumbnails (`sheet.py` row 2 and a 240 px downscale) before locking bloom, hue, and grade.
- **Automated concept-local verification:** running `capture.mjs` on `calm,build,drop,stress`, a 6-frame smooth-motion burst (`motion0..motion5` spaced by `1/60 s`), and a 3-frame shock burst (`shock0..shock2`), then checking pixels with `.venv/bin/python` (NumPy/PIL) inside `<concept>/check.py` for luma quantiles, brightness-normalized structural difference, temporal high-frequency flicker, dark-tone banding and NaN blocks, bit-exact determinism, and real crossfade/additive composites against `docs/port/look/colossus-baseline.jpg`.
- **Hardware GPU profiling:** measuring 120 warmed renders of the frozen capture state with `resolveTimestampsAsync('render')` (and `'compute'` for `swarm`) where supported, alongside `p50`/`p95` wall time and state-switch compile delta.

### (4) What, other than you or me, would show the result is right

- **Real-trace energy order and structural difference:** replaying actual windows from `show__drowning.jsonl.gz` yields strictly rising mean luma (`calm < build < drop`), AND after normalizing each state to the same mean luma, pairwise structural difference between `calm`, `build`, and `drop` remains clearly above a flat brightness-scaling floor, while `stress` (all max, overlapping shock, hue wrap) stays free of NaN blocks and under `0.03` clip.
- **Low temporal flicker in motion:** across 6 consecutive `1/60 s` frames of smooth motion with no triggers, high-frequency frame-to-frame difference (gradient/Laplacian RMS) stays low and steady (ruling out star popping, raymarch slice crawl, and edge strobe), while `shock0..shock2` shows a bounded wave impulse that decays cleanly.
- **Real dual-slot composite survival:** 50/50 crossfade and additive blends against `docs/port/look/colossus-baseline.jpg` keep highlight clipping bounded, keep a true black floor (`luma < 0.02` at least `0.25` in calm and build), and keep silhouette contrast legible at 240 px grayscale.
- **Deterministic, error-free hardware execution:** `capture.mjs` exits 0 on `backend: "webgpu"` with zero console or WebGPU warnings, repeated captures match bit-for-bit, switching states causes zero compile hitch, and warmed `p50`/`p95` plus GPU timestamp data match the pass budget toward 5 ms at 1080p on Apple Silicon.
- **Independent rubric judgment:** scoring the contact sheet and full 1080p frames with `shot-reviewer` against `three/scenes/planet/review/baseline-defects-rubric.md` (and blind against `docs/port/look/planet-baseline.jpg`) confirms every defect of the old scene is gone.

## Rewritten prompt

# Worker brief: concept vertical slice for the Planet slot

Repo `bossi3dj` (cwd), branch `integration/presentable`. Read `AGENTS.md` first and use terms from `GLOSSARY.md`. You build ONE concept, named at the end of this brief, as a production-grade three.js WebGPU/TSL vertical slice inside `three/scenes/planet/concepts/<concept>/`. The user picks one of three concepts from these renders and builds the picked concept for the live show. The old Blender Synthwave Planet is rejected and is never a reference.

## Step 1: Inspect the raw source material before designing

Read these primary files on disk rather than relying on summaries:

1. **Real OSC behavior and contract:** inspect `docs/port/osc/show__drowning.jsonl.gz` using `three/scenes/planet/tools/osc_stats.py` and `three/scenes/colossus/tools/osc_profile.drowning.json`; read `magic/synthwave_magic.py` (the `Out*` formulas) and `osc/contract.json`. Note the real wire behavior that your shaping must handle: `/vj/level` and `/vj/bass` arrive at ~100 Hz with sharp steps (up to `0.34` and `0.63` per step); `/vj/height` (`0.237..0.336`), `/vj/intensity` (`0.32..0.58`), and `/vj/fog` (`0.29..0.46`) move in narrow bands under auto-mode; `/vj/hue` wraps sharply across `0.997 -> 0.000`; `/vj/shock` fires 50 ms pulses (`0.6..1.5`) as close as `0.35 s` apart during drops so waves overlap; `/vj/strobe` is near zero except brief drop flashes.
2. **Live kit color pipeline and host budget:** read `three/kit/API.md`, `three/kit/runtime/kit.js`, and `docs/port/gate0b-notes.md`. Match `three/kit`'s pipeline (`THREE.WebGPURenderer`, `THREE.AgXToneMapping`, `THREE.SRGBColorSpace`, linear HDR with thresholded bloom, `renderer.compileAsync`, and the shared core rows). Because `three-host` spends ~11 ms of the 16.67 ms frame on IPC readback, design the passes and internal resolution scale (`0.5` to `0.75` upscaled cleanly if fragment-bound) to target <= 5 ms on Apple Silicon at 1920x1080 output.
3. **Installed `three@0.187.0` TSL APIs:** inspect `three/node_modules/three/examples/jsm/tsl/` (`display/BloomNode.js`, `display/FSR1Node.js`, `math/Bayer.js`, `math/curlNoise.js`, `utils/Raymarching.js`, `utils/SoftParticles.js`) and `three/scenes/planet/tools/smoke/index.html`, `capture.mjs`, and `sheet.py` so you use verified local imports and exact capture behavior.
4. **Visual floor and companion slot:** inspect `three/scenes/planet/review/baseline-defects-rubric.md`, `three/scenes/colossus/review/concepts-rubric.md`, and `magic/show_magic.py` (how Magic mixes both Syphon feeds). Keep `docs/port/look/planet-baseline.jpg` as the floor to surpass and `docs/port/look/colossus-baseline.jpg` as the real companion image for composite checks.

## Step 2: Build the concept slice

Write all files strictly inside `three/scenes/planet/concepts/<concept>/`:

1. **Real-trace fixture (`extract_traces.py` -> `traces.json`):** write a short stdlib Python script that slices three contiguous 8 to 10 s windows from `docs/port/osc/show__drowning.jsonl.gz` for `calm` (breakdown/low bass), `build` (rising tension), and `drop` (heavy kicks and overlapping shocks), and saves them into `traces.json`. Keep `stress` as a synthetic worst-case timeline (all active core rows at maximum, two overlapping shocks with the second fired `0.1 s` before capture, and `/vj/hue` crossing the `0.99 -> 0.01` seam and landing shifted by `0.5`).
2. **Page and ES modules (`index.html` + modules, no bundler):**
   - Import map pointing `three` and `three/webgpu` to `/node_modules/three/build/three.webgpu.js`, `three/tsl` to `/node_modules/three/build/three.tsl.js`, and `three/addons/` to `/node_modules/three/examples/jsm/` (`capture.mjs` serves `three/` as web root).
   - URL params: `state`, `w`, `h`. Support:
     - Primary states: `calm`, `build`, `drop`, `stress` (and `idle`, which runs `30 s` of OSC silence to verify deliberate autonomous motion).
     - Motion burst states: `motion0` through `motion5`, which continue `calm` or `build` smooth camera motion with zero triggers for 6 consecutive `1/60 s` steps (`t_capture + k/60`).
     - Impulse burst states: `shock0` through `shock2`, captured at `0.02 s`, `0.15 s`, and `0.60 s` after a drop shock impulse.
   - **Deterministic fixed-step simulation:** step from `t = 0` at exact `dt = 1/60 s` with a seeded PRNG (same URL produces bit-exact pixels). Apply your live control shaping on every step: sanitize out-of-range or NaN inputs, smooth `/vj/hue` along the shortest arc on the unit circle, apply asymmetric attack/release envelopes tuned to the real wire ranges in `traces.json`, and accumulate overlapping `/vj/shock` pulses without abruptly resetting an active wave.
   - **Zero per-frame JS allocations** inside the step and render loop.
3. **Film-grade WebGPU/TSL lookdev craft:**
   - **Color and post pipeline:** render linear HDR into `THREE.RenderPipeline` with `pass(scene, camera)` and thresholded `bloom` (`three/addons/tsl/display/BloomNode.js`), `THREE.AgXToneMapping`, and `THREE.SRGBColorSpace`. Add subtle blue-noise or Bayer dithering (`Bayer.js`) before output to eliminate 8-bit gradient banding in dark skies.
   - **Value-first composition:** establish a clear 3-stop hierarchy (true black negative space, sculpted mid-value structure with micro-scale breakup, concentrated focal peak) that reads cleanly at 240 px grayscale before bloom or color. Make `calm`, `build`, and `drop` distinct in form, density, turbulence, and silhouette rather than brightness alone. Keep the camera lens free of beat pumping.
   - **Flicker-free rendering:** prevent sub-pixel shimmer in the shader using analytic anti-aliasing (`fwidth` / pixel-footprint cone filtering on stars, rings, ribbons, and particle splats) and smooth raymarch/ribbon sampling without slice banding.
4. **Honest GPU timing and pre-warming:**
   - Call `await renderer.compileAsync(scene, camera)` during init and warm up all active state branches so switching `calm -> drop -> stress` triggers zero compile hitches.
   - Create `WebGPURenderer` with `{ antialias: true, powerPreference: "high-performance", trackTimestamp: true }`.
   - For primary states (`calm`, `build`, `drop`, `stress`), render the exact capture frame, then benchmark 120 renders of that frozen capture state (without advancing simulation time) and report in `window.__vjInfo`: `{ backend, width, height, internalScale, msPerFrame, p50Ms, p95Ms, maxMs, gpuRenderMs, gpuComputeMs, timestampSupported, drawCalls, switchCompileMs }`, using `renderer.resolveTimestampsAsync("render")` (and `"compute"` if applicable) when `timestamp-query` is supported, and `device.queue.onSubmittedWorkDone()` for wall times. Re-render the exact capture frame if needed and wait one `requestAnimationFrame` before setting `window.__vjReady = true` so the captured PNG always matches the capture timestamp. Skip the 120-frame benchmark loop on `motion*` and `shock*` states so burst captures finish quickly.
5. **`CONCEPT.md`:** document:
   - Named film, game, or motion-design references and the exact visual mechanics taken from each (value ratio, color temperature, framing, lens grammar).
   - Temporal grammar across `calm`, `build`, `drop`, and `30 s` OSC silence across three timescales (sub-second hits, multi-bar phrases, slow drift).
   - Signal table: contract row, observed live wire band from `show__drowning.jsonl.gz`, physical visual mechanism, transfer curve, attack/release ms, and worst-case clamp (noting which rows are shared core v0 vs proposed scene rows in `three/kit/API.md`).
   - Pass-by-pass GPU budget: passes, internal scale, raymarch steps or compute particle count, texture/buffer footprint, measured warmed `p50`/`p95` and GPU timestamp numbers, and path to <= 5 ms at 1080p on Apple Silicon.
   - Contrast with the Colossus slot (scale, spatial frequency, palette temperature, focal placement, and live composite behavior).

## Step 3: Acceptance and self-verification (iterate until all pass)

Write a small concept-local script `three/scenes/planet/concepts/<concept>/check.py` (using `.venv/bin/python`, NumPy, and PIL) and run all checks from repo root:

```sh
node three/scenes/planet/tools/capture.mjs scenes/planet/concepts/<concept>/index.html three/scenes/planet/concepts/<concept>/shots calm,build,drop,stress
node three/scenes/planet/tools/capture.mjs scenes/planet/concepts/<concept>/index.html three/scenes/planet/concepts/<concept>/shots motion0,motion1,motion2,motion3,motion4,motion5,shock0,shock1,shock2,idle
.venv/bin/python three/scenes/planet/tools/sheet.py three/scenes/planet/concepts/<concept>/shots calm,build,drop,stress three/scenes/planet/concepts/<concept>/sheet.png
.venv/bin/python three/scenes/planet/concepts/<concept>/check.py
```

The task passes only when every criterion below passes:

1. **Runtime and determinism:** `capture.mjs` exits 0 for every state; every state JSON has `ready: true`, zero console errors or warnings, `backend: "webgpu"`; a second capture of `drop` matches the first PNG bit-for-bit; `switchCompileMs` shows no cold compile hitch.
2. **Luminance and headroom (`sheet.py`):** `calm`, `build`, `drop` luma means strictly rise; `calm` and `build` `black` (`luma < 0.02`) at least `0.25`; no state has `clip` (`luma > 0.98`) above `0.03`; `add_clip` under `0.25` for `calm` and `build`; zero NaN or black-block corruption in any state (including `stress` and `idle`).
3. **Structural separation (`check.py`):** after rescaling each of `calm`, `build`, and `drop` to the same mean luma, every pair still shows clear structural difference (normalized L1 or `1 - SSIM` clearly above a flat brightness-gain floor) so the states are not brightness-scaled copies.
4. **Temporal stability in motion (`check.py`):** across `motion0..motion5`, frame-to-frame high-frequency gradient/Laplacian delta stays low and steady (no sub-pixel star popping, thin-line shimmer, or raymarch slice crawl); across `shock0..shock2`, pixel delta rises on impact and decays smoothly without blowing out highlights.
5. **Real two-slot composite and thumbnail read (`check.py`):** 50/50 crossfade and additive blends of `calm`, `build`, and `drop` with `docs/port/look/colossus-baseline.jpg` keep highlight clip bounded (`< 0.05` on crossfade; `< 0.25` on additive for `calm` and `build`), preserve true black floor, and keep clear silhouette contrast when downscaled to 240x135 grayscale.
6. **Visual bar:** inspect your own `sheet.png` and full-resolution PNGs against `three/scenes/planet/review/baseline-defects-rubric.md` and iterate on composition, optical realism, and finish until each frame reads as a high-end film VFX shot or title sequence, not a shader demo.

## Rules (strict guardrails)

- **One writer per area:** write only inside `three/scenes/planet/concepts/<concept>/`. Do not edit any other folder (`three/host`, `three/kit`, `three/scenes/planet/tools`, `osc/`, `magic/`), and do not touch git state.
- **No commits by the worker:** no commits, no pushes, no package installs, and no network access.
- **Ports and shared GPU:** do not bind udp `9200` to `9202`, `9210`, `9211`, or `6454`, and do not launch Blender, Godot, Magic, or `three-host`.
- **Self-contained assets:** procedural geometry, compute buffers, and procedural textures generated in code only.

## Concepts (build only the one named at the end)

- `horizon`: close-orbit black hole with an accretion disk ray-marched through Schwarzschild light bending in a fullscreen TSL pass: true black shadow with an asymmetric sharp photon ring and faint secondary sub-ring, the disk's far side lensed over and under the shadow, relativistic Doppler beaming shifting the approaching side brighter and hotter (blue-white) and the receding side dimmer and deeper ember, Keplerian sheared volumetric plasma filaments (no smooth toy rings), and gravitationally lensed, cone-filtered background stars that never flicker in motion. References: *Interstellar* (Double Negative's DNGR lensing renders), *2001: A Space Odyssey* Star Gate. `/vj/level` drives radiative temperature and inner plasma glow, `/vj/bass` thickens vertical disk turbulence and tidal shear, `/vj/beat` pulses the photon ring cleanly, `/vj/shock` launches a radial relativistic density/lensing ripple across the disk and lensed starfield (supporting overlapping waves), `/vj/height` tilts inclination around the real active wire band (edge-on to high oblique across the observed range, wider on manual sweep), and `/vj/hue` rotates the temperature palette smoothly along the unit circle without losing hot-core luminance.
- `aurora`: polar night above a fractured, wind-scoured black lake-ice plain; layered volumetric folded aurora curtains with physically grounded altitude emission bands (crisp violet-magenta lower cutoff fringe, luminous emerald vertical ray core, faint high-altitude crimson upper veil), anisotropic Fresnel reflections that streak across rough ice fractures and frost patches rather than a flat plastic mirror, atmospheric depth separating foreground ice cracks from distant polar ridge silhouettes, and sharp cone-filtered stars. References: BBC *Frozen Planet* aurora time-lapses, *Prometheus* opening Iceland twilight. `/vj/level` lifts curtain energy and altitude reach, `/vj/bass` intensifies and reddens the lower nitrogen fringe, `/vj/beat` sends a travelling magnetic fold ripple along the curtains, `/vj/shock` ignites a zenith coronal burst that fans outward and settles cleanly, `/vj/hue` shifts emission spectra along the unit circle, and `/vj/fog` lays low ground mist over the ice within the real wire range without lifting the sky's black floor.
- `swarm`: a dark planet sculpted from ~0.5M to 1M WebGPU compute-simulated particles with deliberate spatial hierarchy: dense continental topography clusters, a glowing night-side band of clustered city lights clipped cleanly across a physical day/night terminator, layered orbital debris rings and sparse satellite arcs, and deep black void around the limb. References: Refik Anadol's high-density data sculptures, Territory Studio's orbital screen graphics. Compute passes advance curl-noise orbital drift, radial breathing, and ballistic shock-front shear plus damped gravitational reformation; soft size-attenuated HDR particle splats prevent sub-pixel twinkle and additive whiteout. `/vj/level` scales active emissive density and city-light intensity, `/vj/bass` breathes the planetary shell radially, `/vj/beat` sweeps orbital resonance pulses through the debris rings, `/vj/shock` tears particles loose along a propagating shock front that drifts and reforms smoothly under overlapping pulses, and `/vj/height` pulls framing from close oblique limb skim to full-planet orbital read across the real wire band.

Your concept: `<concept>`.

