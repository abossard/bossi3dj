Every brief (session brief or Copilot worker brief) goes through this before it is sent. Prepend it to the draft brief and send both to the Copilot worker (`gemini-4-neon`, xhigh, long_context, tools denied); the rewritten prompt it returns is the brief.

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that.

The reviewer keeps the repo rules (AGENTS.md, ports, one writer per area, no commits by the worker) in the rewritten brief. Return only the four answers and the rewritten prompt as Markdown.

---

# Worker brief (draft): fix round for ONE Colossus concept

Repo `bossi3dj`, branch `integration/presentable`, main checkout. You are a fresh Copilot worker. Read `AGENTS.md`. Do not commit, push or touch git state. Two other workers fix the other two concepts at the same time; touch only your concept's folder.

## Where things are

- Concept round 1 built three standalone three.js 0.187 WebGPU/TSL concept pages for a live VJ scene (Colossus slot) in `three/scenes/colossus/concepts/<concept>/` (`index.html`, `scene.js`, `concept.md`), with shared code in `concepts/shared/` (`signal.js`, `concept_host.js`), real OSC slices in `concepts/osc_slices.json`, renderer `concepts/render.mjs <concept>`, checker `.venv/bin/python concepts/check.py <concept>`. Original brief: `three/scenes/colossus/briefs/concepts.md`; the rules and gates there still hold (no state-name branching, true black floor, live-mix gates against the Planet plate, telemetry).
- A blind reviewer judged the frames against `three/scenes/colossus/review/concepts-rubric.md` (frozen; read it, it is the bar). Its verdict per concept is in `three/scenes/colossus/review/r1-verdict.json`.
- The user will pick one of the three concepts from these frames. A concept that looks like a block-out loses the pick for the wrong reason. The bar: a still from a high-end title sequence or film VFX shot.

## Task

Fix every failed criterion of your concept so that each of its 4 frames and its sheet would pass the rubric, without losing what passed. Read your concept's `scene.js` and `concept.md`, then the verdict, then look at your current frames (`concepts/out/<concept>_*.png`, `out/value/`, `out/sheet_<concept>.png`). Iterate: change, render your concept only, look, repeat, until you judge every frame passes. Keep frame cost sane: report warm-loop ms at 1920x1080 and at 960x540 (the live scene renders at internal resolution about 0.5 to 0.75 of 1080p in about 5 ms).

Per concept:

- `monolith_weather`: C6 on all frames (flat beige ground band at the bottom, untextured trapezoid boxes, dither hatching right of the glow, blotchy noise on the blocks, bloom blob clipping the building edge) and C5 (idle, build and drop are the same picture with the glow raised). Needs real architectural material and massing detail, a dark ground that falls off into fog instead of a bright band, clean volumetrics without hatching, and states that differ in structure and light (for example: fog sea level, shafts that open, the key light angle, what is revealed), driven by the OSC slice through the conditioning layer.
- `tectonic_wake`: C4 on all frames (tight bust crop with no scale cue: it reads as a statue or a man), C7 (cracks cover the whole torso as fine all-over detail; the slot needs macro forms), C6 on idle (blotchy black stains across the chest, ragged cut-off at the bottom edge). Needs a framing that proves tens of metres of height (pull back to the whole kneeling figure in a landscape, or a scale cue such as tiny figures, a structure at its knee, atmospheric falloff), and fissures organised into a few large macro rifts that grow with energy rather than a uniform crack net.
- `gravity_lattice`: passes except the drop frame: C6 (the debris in the lower third are flat pale-blue untextured cubes with soft bloom blobs). Also the minor grey tile patch lower left in hero and a weaker value hierarchy in idle. Make the drop's falling and re-stacking slabs read as the same material and light as the towers (bevelled, edge-lit, motion-implied), and keep the rest as it is.

## Acceptance test

- `node three/scenes/colossus/concepts/render.mjs <concept>` exits 0, zero console, page or WebGPU errors, backend `webgpu`.
- `.venv/bin/python three/scenes/colossus/concepts/check.py <concept>` exits 0 (all original gates).
- `concept.md` updated where the concept changed (mechanics, OSC grammar, GPU numbers).
- Final message: what you changed against each failed criterion, the check table for your concept, warm-loop ms at both sizes.

## Rules

- Write only inside `three/scenes/colossus/concepts/<concept>/`. If you must change `shared/`, `render.mjs` or `check.py`, do not: say what you need in the final message instead.
- No installs, no network, no git, no ports other than the renderer's own loopback server, no Syphon, no Blender, Godot or Magic.
- Shell allowed: `node`, `.venv/bin/python`, `python3`, `jq`, read-only commands.
