I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

Keep these repo rules in the rewritten brief: AGENTS.md, the ports, one writer per area, no commits by the worker, one shared headless Chrome and no windows. Answer (1) to (4) briefly, then the full rewritten prompt under the heading '## Rewritten prompt'.

---
# Worker brief (draft): swarm fix round 2

Repo `bossi3dj` (cwd), branch `integration/presentable`. Read `AGENTS.md` first. You improve ONE existing concept page, `three/scenes/swarm/concepts/swarm/` (three.js 0.187 WebGPU/TSL, deterministic `?state=` page, `CONCEPT.md`, `check.py`, `extract_traces.py`, `traces.json`, `shots/`). Read all of it before changing anything. The user picked this concept for the live show's Planet slot out of three; in their words it is "the one with the rings". After this round it is ported to the shared kit for production, so the look decided here is the look of the show.

## What the independent reviewer found (round 1, frozen rubric `three/scenes/swarm/review/concepts-rubric.md`, verdict `three/scenes/swarm/review/round1/verdict.md`)

Failed items 3 and 5; scores 3 4 2 4 3 4 3 3.
- It reads as a rendered ringed planet. At full size there are no discrete particles or debris, only grainy speckle on the face and soft ring bands. The concept's identity, a planet built from a swarm, is not visible.
- Calm, build, drop and stress are the same planet and rings, only larger, brighter and hue-shifted: no structural change.
- No single concentrated peak: the disc and the rings are all similar mid-grey.
- Rings fill the lower half of the frame at drop and stress, so a second source mixed on top clips and the two slots merge.
- Its blue collides with the other slot: Colossus' picked concept (Gravity Lattice, frames `three/scenes/gravity_lattice/concepts/out/gravity_lattice_{idle,build,drop,hero}.png`) is grey slabs with one cobalt light plane (OKLCH hue about 264). 71 to 99.7 % of swarm's saturated pixels lie within 20 degrees of Lattice's dominant hue.
- City-light speckle could crawl in motion.

## What to change

1. Keep the rings as the hero (the user's reason for the pick), but make the swarm visible: planet and rings are built from discrete particles that read as particles at 1080p (resolved points and streams, not noise). Calm: near-solid planet, rings as dense calm bands. Build: the rings resolve into streams and clumps of particles, debris lifts off the limb. Drop: a shock front shears the surface and the rings, fragments fly and then reform. Stress (all max, overlapping shocks): composed chaos, never a white-out.
2. One concentrated focal peak: dark planet face, one bright rim or eclipse flare (light from behind the planet, forward-scattering ring particles). Clear value hierarchy in the luma row.
3. Frame fill: bright structure stays a minority of the frame in every state, with large true-black areas; at drop and stress the camera does not push the rings across the frame.
4. Palette: warm. Sodium gold, amber and white, city lights warm; any cool accent at OKLCH hue 190 or below. Nothing in OKLCH hue 230 to 290 (that is the other slot's colour). `/vj/hue` rotates within a range that keeps out of that band.
5. Particle points are filtered so they never twinkle or crawl in motion (pixel-footprint splats, no sub-pixel points).

## Acceptance test (run it, iterate until all pass)

Existing: `capture.mjs` for `calm,build,drop,stress` and the burst states, `sheet.py`, and `check.py` all pass as in round 1 (ready, zero console errors and warnings, webgpu, bit-identical recapture of drop, rising luma calm < build < drop, clip ≤ 0.03, black floor, motion stability, shock decay).

New, add to `check.py`:
- Hue: `.venv/bin/python three/scenes/swarm/tools/mix.py <state>.png three/scenes/gravity_lattice/concepts/out/gravity_lattice_<idle|drop>.png <out>` gives `hue_overlap` ≤ 0.10 for calm vs idle and drop vs drop, and `add_clip` ≤ 0.05.
- Frame fill: share of pixels with luma > 0.05 ≤ 0.35 in every primary state.
- Structure: after matching mean luma, `1 - SSIM` between calm and drop ≥ 0.45 and between calm and build ≥ 0.30.
- Particles visible: count of isolated local maxima (3x3, at least 0.08 above the 5x5 neighbourhood mean) ≥ 1500 in build and drop at 1920x1080.
- GPU: `p50Ms` ≤ 5.0 at the capture state (indicative, the machine is shared).

Look at your own full-size PNGs and the sheet and iterate on the look, not only the numbers. Do not write or claim a shot-reviewer verdict; the reviewer runs after you.

## Rules

- Write only inside `three/scenes/swarm/concepts/swarm/`. No other folder, no git, no commits, no installs, no network.
- One shared headless Chrome: use only `three/scenes/swarm/tools/capture.mjs` (it attaches to the shared browser and opens its own tab). Never start a browser, `open`, a viewer, `three-host`, Blender, Godot or Magic. Nothing may open a window.
- Never bind udp 9200 to 9202, 9210, 9211, 6454, 19201, 19210, 19222.
- Procedural content only, no downloaded assets.
- Final message: what changed, the check numbers, credits are logged by the caller.
