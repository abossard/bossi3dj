Every brief (session brief or Copilot worker brief) goes through this before it is sent. Prepend it to the draft brief and send both to the Copilot worker (`gemini-4-neon`, xhigh, long_context, tools denied); the rewritten prompt it returns is the brief.

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

The reviewer keeps the repo rules (AGENTS.md, ports, one writer per area, no commits by the worker, no Blender, only the shared headless Chrome) in the rewritten brief. Return only the four answers and the rewritten prompt as Markdown.

---

# Worker brief (draft): Gravity Lattice production build, part 1

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` and `GLOSSARY.md`. Do not commit, push or touch git state.

## Where things are

- The user picked the concept **Gravity Lattice** for the Colossus slot of a live VJ show: two monumental towers of tens of thousands of instanced basalt and steel slabs, seen from far below in a worm's-eye view, converging into a black chasm; one razor-thin cobalt light plane (OKLCH hue about 264) slices the gap; at build the slabs shear into cantilevered blocks, at a drop they break loose and fall, then re-stack. Concept page and notes: `three/scenes/gravity_lattice/concepts/gravity_lattice/` (`scene.js`, `concept.md`), shared concept code `concepts/shared/signal.js`, real OSC slices `concepts/osc_slices.json`, frames `concepts/out/gravity_lattice_*.png`.
- The blind reviewer passed it on every criterion (`three/scenes/gravity_lattice/review/r2-verdict.json`, rubric `review/concepts-rubric.md`) and named its weaknesses, which this build must fix: all-grey surfaces with little material identity; the drop debris still read as plain boxes; it has no character, nothing the eye attaches to beyond architecture. Its strengths must stay: silhouette, true black chasm, monumental perspective, narrow palette (neutral plus one cobalt), clear state range, about 1 ms per 1080p frame.
- The other slot (Planet) is space and sky: curved forms, rings, particles, high-chroma colour. This slot stays earthbound, rectilinear, vertical and low-chroma; its one hue is cobalt-indigo, away from Planet's cyan (200 to 230) and green or magenta.
- The live scene runs on the kit: read `three/kit/API.md` (changed today; v0.4: 4x MSAA scene pass, FXAA after AgX, scale 0.75..1.0, `?replay=`, shared headless Chrome), `docs/port/kit-post-notes.md`, `three/kit/smoke/scene.js`. The kit owns renderer, HDR, bloom, AgX, dither, AA, resolution scaling (GPU budget 8 ms for the whole frame), OSC intake and arbitration. The scene is `three/scenes/gravity_lattice/scene.js`, built with `node three/kit/build.mjs three/scenes/gravity_lattice` into `dist/`.
- Controls: 15 core rows (`level`, `bass`, `beat`, `hue`, `intensity`, `strobe`, `energy`, `hit`, `shock`, `cam`, `takeover`, `build`, `breakdown`, `drop` trigger, `drop_env`) plus scene rows requested from the kit: `shear`, `collapse`, `datum`, `glow`, `key`, `cam_speed` (check `osc/contract.json` with `jq`; if they are missing, stop and say so). Magic may already shape the scene rows from the music (read `magic/three_show_magic.py`): the scene must not derive them again from build or drop; it adds inertia, attack and decay and physical response only. `/vj/cam` is core int 0..11; the scene takes min(cam, 3) for 4 shots: 0 worm's-eye straight up the chasm, 1 low three-quarter along one tower, 2 close on the datum plane and slab edges, 3 high looking down into the abyss.
- OSC recordings: `docs/port/osc/show__drowning.jsonl.gz` (real song, core rows only) and `docs/port/osc/three_show__synthetic_sim.jsonl.gz` (simulated Magic, every three.js row moves, 10 drops). Replay through the kit: `?replay=/docs/port/osc/<file>&from=<song s>&still=1&t=<s>`, with the repo root served on a loopback port; `?c=` holds win over the replay.

## Task

1. **Control core, pure and tested.** `three/scenes/gravity_lattice/control.js`, no three.js imports, zero allocations per frame: from `f` to the scene state (shear, collapse wave front and per-band fall phase, datum height and glow, key angle, camera shot and move, impulses). Heavy slabs move with damped second-order dynamics, never snap; triggers stay sharp, several edges in one frame keep their effect; frame-rate invariant; autonomous idle keeps moving and never repeats within 20 s; clamps against NaN, whiteout and seizure flicker (at most 3 flashes per second, never full white for more than 2 frames). Tests `three/scenes/gravity_lattice/tests/control.test.mjs`, `node --test`, parametrized: corners, 30/60/120 fps invariance, multi-edge bursts, strobe spam, 20 s idle non-repetition, both recordings replayed (no NaN, bounded).
2. **Scene on the kit.** `scene.js` plus modules in the folder, WebGPU/TSL, `ctx.post` for exposure, bloom and grade. Fix the weaknesses:
   - Material identity: slabs of honed and fractured basalt and blackened steel with bevelled edges, strata, wear and grazing specular breakup; the cobalt light reflects in them; still low-chroma.
   - Debris and the fall: fallen slabs are the same material as the towers, tumble with rotation and motion cues, shed small shards and dust, and re-stack with weight; no flat untextured cubes.
   - Character: give the eye something to follow, for example the datum plane as a living thing (it ripples, splits, scans), a slow pulse travelling up the towers, or the towers breathing; your design, argued in the README.
   - Scale: keep the worm's-eye monumentality in all 4 shots; add scale cues where a shot loses them (tiny structures, falloff into haze-free black).
   - Thin lines: the kit warns that sub-pixel bright lines alias; keep the datum plane and lit edges at least about 1.5 px wide at the internal scale, or fade them by distance.
   - Budget: scene pass at most about 4 ms GPU at the chosen scale (`ctx.post.gpu`); compile every shader variant at init (`renderer.compileAsync`), no stall on the first drop or first cut.
3. **Look and motion evidence.** `three/scenes/gravity_lattice/tools/capture.mjs` uses the kit's shared headless Chrome (`python3 tools/chrome_shared.py start`, CDP 127.0.0.1:19222, open and close your own tabs; never launch your own Chrome, never a visible window). Writes to `three/scenes/gravity_lattice/out/`: 1920x1080 stills for idle, build, drop (0.2 s after a drop edge), drop + 4 s and breakdown, each for cam 0 to 3 (20 frames), from the synthetic replay; a 12-frame motion strip at 0.25 s across a drop; the value pass (no bloom, no grade, greyscale). `.venv/bin/python three/scenes/gravity_lattice/tools/check.py`: per frame luma p1, p5, p99, share below 0.05, clipped share, additive over a Planet frame (`three/scenes/planet/concepts/*/shots/*.png`, read-only) clipped share, structural delta between states in the value pass, strip flicker.

## Acceptance test

- `node --test three/scenes/gravity_lattice/tests/` passes; `node three/kit/build.mjs three/scenes/gravity_lattice` exits 0.
- `node three/scenes/gravity_lattice/tools/capture.mjs` exits 0, backend `webgpu`, zero console, page or WebGPU errors.
- `check.py` exits 0: p1 = 0 and p5 <= 0.02 on every frame; clipped <= 1 %; additive over Planet adds < 5 % clipped; states differ structurally in the value pass; no strip frame-to-frame mean-luma jump > 0.25 except at the drop edge.
- Scene pass GPU ms at the chosen scale (median, p95, first drop, first cut), indicative on a loaded machine.
- You looked at your own frames and iterated until each holds up as a still from a high-end film VFX shot or title sequence; a blind reviewer judges them after you.
- `three/scenes/gravity_lattice/README.md`: the scene, every row and what it does on screen, the shots, the budget, build, capture and test commands.

## Rules

- Write only inside `three/scenes/gravity_lattice/`, not `concepts/` (the record). Kit, contract or host changes: list them in the final message.
- Ports: never bind udp 9200, 9201, 9202, 6454 or http 8765, 9210, 9211. No Syphon. No `three-host` window, headless only.
- Fewer windows (the user's ask): only the shared headless Chrome; nothing may steal focus; no `open`.
- No Blender in any form, `blender -b` included (the user's ask); no Godot or Magic.
- No installs, no network, no git. Shell: `node`, `.venv/bin/python`, `python3`, `jq`, read-only commands. JSON with `jq`.
- Final message: what you built, test tail, check table, GPU ms, kit requests, anything not met.
