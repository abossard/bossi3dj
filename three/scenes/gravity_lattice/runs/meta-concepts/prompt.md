Every brief (session brief or Copilot worker brief) goes through this before it is sent. Prepend it to the draft brief and send both to the Copilot worker (`gemini-4-neon`, xhigh, long_context, tools denied); the rewritten prompt it returns is the brief.

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

The reviewer keeps the repo rules (AGENTS.md, ports, one writer per area, no commits by the worker) in the rewritten brief. Return only the four answers and the rewritten prompt as Markdown.

---

# Worker brief (draft): three concept frames for the Colossus slot

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md` first. Do not commit, do not push, do not touch git state.

## Context

- Two live VJ scenes, each a three.js page in a Tauri host that publishes Syphon; Magic Music Visuals mixes the two slots live (crossfade, additive, luma key, hard cut) and drives both with OSC `/vj/*`, continuous rows `0..1`. A scene owns no music logic.
- This slot ("Colossus slot") gets a brand-new scene. The old Godot scene is rejected by the user; it is not a reference. Quality bar: far above it, film and AAA-game grade.
- The other slot (Planet) is open, wide, horizon-based, colourful. This slot must contrast with it on measurable axes: deeper black floor (p1 luma ~0, p5 < 0.03), narrower palette, macro forms (low dominant spatial frequency), vertical composition and scale, slow heavy camera, hard impacts.
- Real OSC on a real song (`three/scenes/colossus/tools/osc_profile.drowning.json`, from `docs/port/osc/show__drowning.jsonl.gz`): `/vj/level`, `/vj/bass`, `/vj/beat` at ~100 Hz with 240 to 390 rising edges per 287 s; `/vj/shock` trigger ~0.4/s, amplitude 1.5 on a drop; `/vj/intensity`, `/vj/cam_speed` slow; `/vj/hue` drifts. No build/breakdown/drop row on the wire yet (the kit session may add them).

## Task

Build 3 distinct concepts as standalone three.js pages under `three/scenes/colossus/concepts/<concept>/` and render each to PNG. Working names (keep or improve):

1. **Monolith Weather.** A colossal brutalist structure or figure half-swallowed by volumetric fog, one hard low key light, shafts through the fog. References: Greig Fraser's *Dune* (2021) and Roger Deakins' *Blade Runner 2049* (orange haze, scale through atmosphere), Tarkovsky's *Stalker*. Signature technique: raymarched height fog with light shafts.
2. **Titan Wake.** A kneeling giant in an ink-black void, read only by rim light and emissive fissures in its surface that pulse with the music and split open on a drop. References: the Engineer reveal in *Prometheus*, Ash Thorp's title work, *Annihilation*'s shimmer. Signature technique: emissive crack network from a TSL noise field on the mesh, thresholded bloom on the veins only.
3. **Gravity Lattice.** A vast field of instanced monolithic slabs seen from below, strict monochrome with one accent light line; on a drop the slabs fall and re-stack. References: Ryoji Ikeda's *test pattern* and *datamatics*, Tarik Barri, the folding city in *Inception*. Signature technique: 30k+ GPU-instanced slabs with analytic AO, one TSL instance-transform per state.

Per concept, 4 frames at 1920x1080: `hero.png`, `idle.png` (silence, autonomous motion only), `build.png` (tension rising), `drop.png` (impact). Each state is set by fixed OSC-like inputs the page reads from the URL (`?state=idle|build|drop|hero&t=<seconds>`) so frames are reproducible; no real OSC needed.

Per concept, a `concept.md` (one page): references broken into mechanics (key-to-fill ratio, palette in OKLCH, black floor, negative space, silhouette and scale cues, focal length and camera grammar), state grammar across a song (idle, breakdown, build, drop; how it avoids repeating within 20 s), proposed OSC rows (shared core plus scene rows, each with wire range and transfer curve, triggers vs slow controls), signature technique and its GPU cost estimate at 1080p on Apple Silicon.

## Rules

- three.js `0.187.0` from `three/node_modules/three` (WebGPURenderer and TSL, `three/webgpu`, `three/tsl`); it falls back to WebGL2 if WebGPU is missing, say which backend rendered.
- Value first: the silhouette and 3-value hierarchy must read at 240 px wide before bloom and grade. True blacks; no milky lifted floor.
- Render with Google Chrome (`/Applications/Google Chrome.app`) through `playwright-core` from a `package.json` in `three/scenes/colossus/` (not `three/package.json`); script at `three/scenes/colossus/concepts/render.mjs`, one command renders all 12 frames into `three/scenes/colossus/concepts/out/`.
- Write only inside `three/scenes/colossus/`. No network ports, no Syphon. Machine is shared and loaded; renders are stills, not fps claims.
- Do not look at images yourself beyond what you need to fix a render; the reviewer judges them.

## Acceptance test

- `node three/scenes/colossus/concepts/render.mjs` exits 0 and writes 12 PNGs, 1920x1080, each with luma p1 <= 0.02 and not uniform (std > 0.05); `python3 three/scenes/colossus/concepts/check.py` (stdlib or `.venv` PIL/numpy) prints that table per frame.
- 3 `concept.md` files with every section above.
- Final message: per concept, backend used, files, and the check table.
