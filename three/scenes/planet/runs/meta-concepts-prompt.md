I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

Keep these repo rules in the rewritten brief: AGENTS.md, the ports, one writer per area, no commits by the worker. Answer (1) to (4) briefly, then the full rewritten prompt under the heading '## Rewritten prompt'.

---
# Worker brief (draft): concept frames for the Planet slot

Repo `bossi3dj` (cwd), branch `integration/presentable`. Read `AGENTS.md` first. You build ONE concept, named at the end of this brief, as a quick but production-grade three.js page that renders four musical states to 1920x1080 stills. The user picks one of three concepts from these stills; the picked one is then built for the live show. The old Blender "Synthwave Planet" is rejected by the user and is not a reference.

## Context

- Live VJ show: Magic Music Visuals analyses the music and sends OSC `/vj/*` controls (0..1 floats, triggers as short pulses) to the scene; the scene renders and publishes Syphon; Magic mixes this slot with a second slot (Colossus) by crossfade and additive blend. The scene owns no music logic.
- Real OSC numbers from a recorded show (`docs/port/osc/show__drowning.jsonl.gz`, `three/scenes/planet/tools/osc_stats.py`): `/vj/level` 100 Hz p10 0.22 p50 0.43 p90 0.66; `/vj/bass` p10 0.04 p50 0.30 p90 0.52, 387 rising edges in 287 s; `/vj/beat` fast-decaying envelope, p50 0.02 p90 0.38; `/vj/shock` 50 ms pulse at amplitude 0.6 to 1.5 (not 0/1), 0.9 Hz; `/vj/strobe` rare sharp flashes; `/vj/hue` slow drift; `/vj/intensity`, `/vj/cam_speed`, `/vj/height`, `/vj/fog` slow section envelopes (higher in drops, lower in breakdowns).
- Host: three.js `0.187.0` (`three/node_modules/three/build/three.webgpu.js`, `three.tsl.js`), WebGPURenderer with TSL node materials. Live, the host spends ~11 ms of the 16.67 ms frame on readback, so the scene must render in about 5 ms at 1080p output on Apple Silicon; internal resolution may scale (render at 0.5 to 0.75 and upscale). Design for that budget now.
- Defects of the rejected scene, to avoid: pastel sky filling half the frame (no black floor, clips under additive mix); one hue at one value across terrain (no depth or silhouette); centred sun and mid-frame horizon with empty planes; 1 px lines and grid textures that strobed and shimmered live; noise terrain and clip-art props that read as a tech demo; camera lens pulsing on the beat.

## What to build

In `three/scenes/planet/concepts/<concept>/` only:

1. `index.html` plus ES modules, no bundler, an import map pointing `three/webgpu` and `three/tsl` at `/node_modules/three/build/...` (the capture server serves `three/` as web root).
2. URL params: `state` in `calm`, `build`, `drop`, `stress`; `w`, `h`. Each state is a scripted OSC timeline (values per row over virtual time) that the page steps at a fixed 1/60 s from t=0 to the state's capture time, with every control shaped and damped exactly as it would be live (attack/release, curves), then renders one frame and sets `window.__vjReady = true` and `window.__vjInfo = { backend, msPerFrame }`. Seeded randomness only: the same URL gives the same pixels. `stress` is all core rows at maximum with a shock fired 0.1 s before capture and hue shifted 0.5.
3. `msPerFrame`: after the capture frame, render 120 more frames at the capture state and report the mean wall time per frame (render plus `await` of the GPU queue). Indicative only, the machine is loaded.
4. `CONCEPT.md`: references (named film, game, motion-design works and what is taken from each), temporal grammar (calm, build, drop, idle with no OSC for 30 s; sub-second hits, multi-bar phrases, slow drift), signal table (row, wire range, visual mechanism, transfer curve, attack/release ms, clamp), GPU budget (passes, internal scale, estimated ms), and what makes it contrast with a monumental, hazy, earthbound Colossus slot.

## Acceptance test (run it yourself, iterate until it passes)

```
cd three && node scenes/planet/tools/capture.mjs scenes/planet/concepts/<concept>/index.html ../three/scenes/planet/concepts/<concept>/shots calm,build,drop,stress
cd .. && .venv/bin/python three/scenes/planet/tools/sheet.py three/scenes/planet/concepts/<concept>/shots calm,build,drop,stress three/scenes/planet/concepts/<concept>/sheet.png
```

Passes when: every state `ready: true`, zero console errors or warnings, backend `webgpu`; luma numbers from `sheet.py`: calm, build, drop means strictly rising; calm and build `black` (luma < 0.02) at least 0.25; no state `clip` above 0.03; `add_clip` under 0.25 for calm and build; `msPerFrame` reported. You may view your own PNGs to judge the look; iterate on the look, not only the numbers. The bar is a frame from a high-end title sequence or film VFX shot, not a shader demo.

## Rules

- Write only inside `three/scenes/planet/concepts/<concept>/`. Do not touch other folders, `three/host`, `osc/`, `magic/`, git state. No commits, no pushes, no installs, no network.
- Do not bind udp 9200 to 9202, 9210, 9211, 6454, and do not run Blender, Godot, Magic or `three-host`.
- No external assets you cannot generate in code (procedural textures and geometry only), so the look holds without downloads.

## Concepts (you build the one named at the end)

- `horizon`: a black hole with a thin accretion disk seen from close orbit, gravitational lensing ray-marched in a fullscreen TSL pass (bent rays, photon ring, the disk's far side lensed over the top, Doppler beaming making one side hotter), a lensed star field. Near-total black floor, one white-hot ring. References: Interstellar (Double Negative's lensing renders), 2001's Star Gate. Level heats the disk, bass thickens inner turbulence, beat flashes the photon ring, shock sends a ripple through the disk and the lensed stars, height tilts the view from edge-on to top-down, hue rotates the disk's temperature palette.
- `aurora`: polar night; aurora curtains (layered folded ribbon sheets, vertical ray structure, green core with magenta lower fringe) over a black glass ice plain that mirrors them, distant ridge silhouettes, sharp stars. References: BBC Frozen Planet aurora time-lapses. Level lifts curtain height and brightness, bass reddens the lower fringe, beat sends a fold ripple along the curtains, shock bursts a corona at the zenith, hue moves the gas colours, fog lays mist on the ice.
- `swarm`: a planet made of about a million GPU compute particles: continents as dense points, a night-side band of city lights, orbital debris rings and satellite trails; drops shear particles loose along a shock front that then reform. References: Refik Anadol's data sculptures, Territory Studio's screen graphics. Level sets emissive density, bass breathes the shell radially, beat pulses the rings, shock disintegrates along a front, height moves from close orbit to the whole planet in frame.

Your concept: `<concept>`.
