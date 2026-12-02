Every brief (session brief or Copilot worker brief) goes through this before it is sent. Prepend it to the draft brief and send both to the Copilot worker (`gemini-4-neon`, xhigh, long_context, tools denied); the rewritten prompt it returns is the brief.

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

The reviewer keeps the repo rules (AGENTS.md, ports, one writer per area, no commits by the worker) in the rewritten brief. Return only the four answers and the rewritten prompt as Markdown.

---

# Worker brief (draft): Tectonic Wake production build, part 1

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` and `GLOSSARY.md`. Do not commit, push or touch git state.

## Where things are

- The user picked the concept **Tectonic Wake** for the Colossus slot of a live VJ show: a giant carved basalt figure, kneeling, seen from a low angle in a black void, with ember-red to white-gold rifts across its body; a tiny shrine and a person-sized figure at its feet give the scale. Concept page and notes: `three/scenes/tectonic_wake/concepts/tectonic_wake/` (`scene.js`, `concept.md`), shared concept code `concepts/shared/` (`signal.js`), real OSC slices `concepts/osc_slices.json`, frames `concepts/out/tectonic_wake_*.png`.
- The blind reviewer passed the concept (`three/scenes/tectonic_wake/review/r2-verdict.json`, rubric `review/concepts-rubric.md`) with these weaknesses, which this build must fix: idle, build and drop are the same pose and framing with only the crack glow changing; the head is a boxy visor; under Magic's additive mix the grey body washes to cyan; about 15 ms per 1080p frame (fullscreen SDF raymarch).
- The live scene runs on the kit: read `three/kit/API.md`, `docs/port/kit-post-notes.md` and `three/kit/smoke/scene.js`. The kit owns renderer, HDR target, bloom, AgX, dither, FXAA, internal resolution scaling (`ctx.post.scale` 0.5..1.0, GPU budget default 8 ms for the whole frame), OSC intake and arbitration. The scene is `three/scenes/tectonic_wake/scene.js`, built with `node three/kit/build.mjs three/scenes/tectonic_wake` into `dist/`. In headless Chrome (WebGPU), `?still=1&t=<s>&c=<row:value,...>` gives a deterministic frame, `window.__kit` reports backend, ready and error.
- Controls: shared core rows (`level`, `bass`, `beat`, `hue`, `intensity`, `strobe`, `energy`, `hit`, `shock`, `cam`, `takeover`, `build`, `breakdown`, `drop` trigger, `drop_env`) plus the scene rows requested from the kit: `rise`, `rift`, `heat`, `ash`, `key`, `cam_speed` (meanings in `osc/contract.json` once registered; if they are missing there, stop and say so). `f.c.<row>` 0..1, `f.hits.<trigger>` rising edges, `f.peak`. Real-song OSC: `docs/port/osc/show__drowning.jsonl.gz` (the song rows are not in it; they come from the three.js Magic project now).

## Task

1. **Control core, pure and tested.** A module `three/scenes/tectonic_wake/control.js` with no three.js imports: from `f` (controls, hits, dt) to the scene's state (posture, rift opening, heat, ash, key angle, camera shot and move, impulse envelopes). Attack/decay per row, slow inertia for macro mood, fast envelopes for triggers, multiple edges in one frame keep their effect, autonomous idle that keeps moving when no OSC arrives (never repeats within 20 s), clamps so no corner state produces NaN, whiteout or seizure flicker (strobe flashes at most 3 per second, never full-frame white for more than 2 frames). Zero allocations per frame. Tests in `three/scenes/tectonic_wake/tests/control.test.mjs` with `node --test`, parametrized: corner states (all 0, all 1, all rows NaN-free after 10 min), the real `show__drowning` stream replayed through the module (no NaN, bounded outputs, idle continuity over the 3 s pre-roll), multi-edge bursts.
2. **Scene on the kit.** `scene.js` (+ modules in the folder) builds the picked look on the kit API: WebGPU/TSL, uses `ctx.post` for exposure, bloom and grade instead of its own post. Keep what passed (silhouette, true black void, low angle, scale cue, charcoal plus ember palette, rifts as a few big macro forms). Fix the weaknesses:
   - State range in structure, not only glow: `rise` moves the posture (head bowed and kneeling to half risen and looking up), `key` swings the light, `/vj/cam` picks one of 4 shots (0 low wide with the shrine, 1 face close, 2 rifts close, 3 high over the shoulder) with `cam_speed` driving the drift and push, drops crack plates apart and throw ash and debris that settle over seconds.
   - A head and face that read as carved and ancient (brow, cheek planes, closed or ember-lit eyes), not a box.
   - Additive mix: keep the stone's lit values low enough and its hue neutral-warm so additive over a bright colourful scene does not wash to a ghost.
   - Budget: the scene pass at most about 4 ms GPU at the internal scale you choose (report `ctx.post.gpu`), so the kit's whole frame stays inside its 8 ms budget with bloom. A fullscreen SDF raymarch is allowed only if it meets that; otherwise move to meshes (sculpted or generated geometry with TSL displacement and normal detail). Compile every shader variant at init (`renderer.compileAsync`), no stalls on the first drop.
3. **Look and motion evidence.** A capture script `three/scenes/tectonic_wake/tools/capture.mjs` (headless Chrome `--headless=new` over the DevTools protocol on a loopback port, like `three/scenes/tectonic_wake/concepts/render.mjs`) writes to `three/scenes/tectonic_wake/out/`: 1920x1080 stills for idle, build, drop (0.2 s after the drop edge), drop + 4 s, and breakdown, each for cam 0 to 3 (20 frames), plus a motion strip of 12 frames at 0.25 s steps across a drop, and the value pass (no bloom, no grade, greyscale). `.venv/bin/python three/scenes/tectonic_wake/tools/check.py` prints per frame: luma p1, p5, p99, share below 0.05, clipped share, additive over a Planet frame (`three/scenes/planet/concepts/*/shots/*.png`, read-only) clipped share, and frame-to-frame flicker on the strip.

## Acceptance test

- `node --test three/scenes/tectonic_wake/tests/` passes.
- `node three/kit/build.mjs three/scenes/tectonic_wake` exits 0.
- `node three/scenes/tectonic_wake/tools/capture.mjs` exits 0, backend `webgpu`, zero console, page or WebGPU errors, all frames written.
- `check.py` exits 0 with: p1 = 0 and p5 <= 0.02 on every frame; no frame above 1 % clipped; additive over Planet adds under 5 % clipped; strip flicker shows no frame-to-frame mean-luma jump above 0.25 except at the drop edge.
- Scene pass GPU ms at the chosen scale reported from `ctx.post.gpu` (indicative, machine loaded).
- You looked at your own frames and iterated until each holds up as a still from a high-end film VFX shot or title sequence; a blind reviewer judges them after you.
- `three/scenes/tectonic_wake/README.md`: what the scene is, the rows and what each does on screen, the shot list, the budget numbers, how to build, capture and test.

## Rules

- Write only inside `three/scenes/tectonic_wake/` (not `concepts/`, which stays as the record). If you need a kit, contract or host change, do not make it: list it in the final message.
- Ports: never bind udp 9200, 9201, 9202, 6454 or http 8765, 9210, 9211; test slot is udp 19201 and page 19211, but this task needs no OSC port at all. No Syphon. No Blender, Godot or Magic. No `three-host` window; headless only.
- No installs, no network, no git. Shell: `node`, `.venv/bin/python`, `python3`, `jq`, read-only commands. JSON with `jq`.
- Final message: what you built, test output tail, check table, GPU ms, the list of kit requests, and anything you could not meet.
