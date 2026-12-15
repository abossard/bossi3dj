I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

Keep these repo rules in the rewritten brief: AGENTS.md, the ports, one writer per area, no commits by the worker, one shared headless Chrome and no windows, every GPU job under tools/gpu_lock.py. Answer (1) to (4) briefly, then the full rewritten prompt under the heading '## Rewritten prompt'.

---
# Worker brief (draft): swarm production build on kit v0.5

Repo `bossi3dj` (cwd), branch `integration/presentable`. Read `AGENTS.md`, `three/kit/API.md` and `docs/port/kit-post-notes.md` first. The user picked the concept `swarm` for the Planet slot of a live VJ show, and its fix round passed an independent reviewer (`three/scenes/swarm/review/round2/verdict.md`). You turn the concept page `three/scenes/swarm/concepts/swarm/` into the production scene on the shared kit: `three/scenes/swarm/scene.js` plus its modules, run by `three-host` live, by Chrome in tests. The look of round 2 is the floor; keep it and fix the three items the reviewer left.

## What to build

1. `three/scenes/swarm/scene.js` (default export `{ name: "swarm", init(ctx), update(f), dispose() }`) and modules beside it, from the concept's `simulation.js`, `scene.js`, `controls.js`. The kit owns renderer, HDR target, bloom, AgX, dither, FXAA, internal resolution scale and sRGB out: remove the concept's own post chain and drive the kit's `ctx.post.exposure`, `ctx.post.bloom.{strength,radius,threshold}` and `ctx.post.grade` instead. Run the particle simulation with `ctx.renderer.compute(...)` in `update` (the kit session is asked to confirm this or name a hook; if `three/kit/API.md` names a hook by the time you read it, use that).
2. Controls only from `f.c`, `f.hits`, `f.peak` (the kit cleans and clamps values). Keep the concept's shaping (attack and release, shortest-arc hue, overlapping shock buffer). Two scene rows are requested from the kit: `/vj/orbit` (0..1, default 0.35, camera from close ring skim to the whole planet) and `/vj/eclipse` (0..1, default 0.4, sun from thin crescent to wide lit side). Read them as `f.c.orbit ?? 0.35` and `f.c.eclipse ?? 0.4` so the scene runs before they land. No music logic: the song rows `/vj/build`, `/vj/breakdown`, `/vj/drop`, `/vj/drop_env` come from Magic.
3. Zero heap allocations in `update`; seeded randomness only (`ctx.random`); pre-compile every pipeline variant in `init` so the first drop never hitches. Idle with no OSC for 30 s holds a deliberate, slowly moving composed frame.
4. The reviewer's three fixes:
   - At drop and stress keep a readable ring path (a band or gap) inside the debris cloud so the rings stay the hero; no hard straight slab edges at stress; stress is not muddy copper.
   - Particle sprites: irregular shapes, some points and short streaks, size and depth variation, softer far particles that form a far plane. No uniform pebble or heart shapes.
   - Remove the vertical orange streaks on the dark planet disc at calm (around x 1260, y 400 to 650 at 1080p); faint far stars or dust for depth.
5. Palette stays warm: chromatic pixels in OKLCH hue 230 to 290 stay at or below 1 % in every state and across the hue sweep (the other slot, Gravity Lattice, owns that band).

## Acceptance test (run it, iterate until all pass; keep every script in `three/scenes/swarm/tests/`)

- `node three/kit/build.mjs three/scenes/swarm` succeeds; `python3 three/tests/kit_smoke.py` still passes.
- Frames come from the built page in the shared headless Chrome, always under the GPU lock: `python3 tools/gpu_lock.py run --owner scene-planet -- node tools/chrome_page.mjs URL --png OUT.png`. Serve the repo root over http on a free port above 18000 that is not 19201, 19210, 19211 or 19222.
- States from the real show recording through the kit's replay (`?replay=/docs/port/osc/show__drowning.jsonl.gz&from=S&still=1&t=T`): pick calm (breakdown), build and drop windows from the concept's `traces.json`; stress from `?still=1&t=T&c=...` with every core row at maximum plus a drop window for real shock edges. All 1920x1080, zero console errors, `window.__kit.backend` is `webgpu`, a second capture of drop is bit-identical.
- Port the concept's `check.py` gates to the kit frames: rising mean luma calm < build < drop, clip ≤ 0.03, black floor ≥ 0.25 in calm and build, structural change (mean-matched `1 - SSIM` ≥ 0.30 calm vs build, ≥ 0.45 calm vs drop), discrete particles (≥ 1500 isolated blobs ≥ 2 px in build and drop), frame fill (luma > 0.05 ≤ 0.35), OKLCH band 230 to 290 ≤ 1 %, mix with `three/scenes/gravity_lattice/out/beauty/{idle,drop}_cam1.png` via `three/scenes/swarm/tools/mix.py` (`hue_overlap` ≤ 0.10, `add_clip` ≤ 0.05).
- OSC conformance: for each row the scene reads, a sweep 0, 0.25, 0.5, 0.75, 1 by `c=` holds changes the pixels measurably and in one direction (no dead zone, no early saturation); each trigger (`shock`, `hit`, `drop`, `beat` edges) changes pixels and decays back.
- Temporal stability: six consecutive 1/60 s frames of smooth motion with no triggers show low, steady high-frequency change (no twinkle, no crawl).
- GPU time: run the page live at fixed 1/60 s (`?fixed=1`) for 600 frames in each state and report `window.__kit.post.gpu` (`totalGpuMs`, `frameMs`, passes) p50 and p95 and `post.scale`. The concept page measured 2.3 ms by wall clock but 7 to 9 ms by WebGPU timestamps; find which is right and why, and write it down. Target: the kit's scaler holds scale ≥ 0.875 at its default budget.
- Look at your own full-size PNGs and iterate on the look, not only the numbers. Do not write or claim a shot-reviewer verdict.
- `three/scenes/swarm/README.md`: how to build, run, test; the signal table (row, wire range, mechanism, curve, attack and release, clamp); the GPU numbers.

## Rules

- Write only inside `three/scenes/swarm/` (not `concepts/`, not `review/`, not `tools/`, not `runs/`). Never edit `three/kit/`, `three/host/`, `tools/`, `osc/`, `magic/`. Anything the kit lacks: write it in `three/scenes/swarm/KIT_REQUESTS.md` and work around it.
- No git, no commits, no installs, no network.
- One GPU-heavy job at a time on the machine: every capture or benchmark runs under `python3 tools/gpu_lock.py run --owner scene-planet -- <command>`. Never run two at once.
- One shared headless Chrome (`tools/chrome_shared.py`); never start a browser, `open`, a viewer, `three-host`, Blender, Godot or Magic. Nothing may open a window.
- Never bind udp 9200 to 9202, 9210, 9211, 6454, 19201, 19210, 19211, 19222.
- Procedural content only.
